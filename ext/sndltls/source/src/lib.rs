// ext/sndltls/source/src/lib.rs
// TLS for Sendurel, as functions of C over rustls.
// rustls does the protocol and no socket: the
// caller feeds it the bytes that came and takes
// the bytes to send. A client does not check the
// certificate of its server inside the handshake.
// The caller asks `sndl_trust_check` with the
// chain once the handshake is done, and the
// session gives and takes no data before
// `sndl_tls_checked` says that it did. A fault
// inside ends the call with `FAULT`, and never
// the program.

use std::collections::VecDeque;
use std::io::{ErrorKind, Read, Write};
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::{Arc, OnceLock};

use rustls::client::danger::{
    HandshakeSignatureValid, ServerCertVerified, ServerCertVerifier,
};
use rustls::client::WebPkiServerVerifier;
use rustls::crypto::{
    aws_lc_rs, verify_tls12_signature, verify_tls13_signature, CryptoProvider,
};
use rustls::pki_types::pem::PemObject;
use rustls::pki_types::{CertificateDer, PrivateKeyDer, ServerName, UnixTime};
use rustls::{
    CertificateError, ClientConfig, ClientConnection, Connection,
    DigitallySignedStruct, Error, RootCertStore, ServerConfig,
    ServerConnection, SignatureScheme,
};

/// A call failed, and `sndl_tls_error` has the text.
const FAILED: i64 = -1;
/// The peer closed its side in order.
const CLOSED: i64 = -2;
/// The certificate of the server is not checked yet.
const UNCHECKED: i64 = -3;
/// A fault inside the library.
const FAULT: i64 = -9;

// the reasons of `sndl_trust_check`
const EXPIRED: i64 = 1;
const WRONG_NAME: i64 = 2;
const UNKNOWN_ISSUER: i64 = 3;
const WITHDRAWN: i64 = 4;
const OTHER: i64 = 5;

/// One end of a connection.
pub struct Session {
    conn: Connection,
    checked: bool,
    error: String,
    /// Data of the peer that the caller has not
    /// read yet. rustls holds little of it, so it
    /// is taken out after each feed.
    plain: VecDeque<u8>,
    /// The peer closed its side in order.
    closed: bool,
}

impl Session {
    fn new(conn: Connection, checked: bool) -> Session {
        Session {
            conn,
            checked,
            error: String::new(),
            plain: VecDeque::new(),
            closed: false,
        }
    }

    /// Reads the packets that came, and moves their
    /// data out of rustls.
    fn process(&mut self) -> Result<(), String> {
        self.conn.process_new_packets().map_err(|e| e.to_string())?;
        let mut buf = [0u8; 16384];
        loop {
            match self.conn.reader().read(&mut buf) {
                Ok(0) => {
                    self.closed = true;
                    return Ok(());
                }
                Ok(k) => self.plain.extend(&buf[..k]),
                Err(e) if e.kind() == ErrorKind::WouldBlock => return Ok(()),
                Err(e) if e.kind() == ErrorKind::UnexpectedEof => {
                    return Err(
                        "the peer ended the connection without closing it".into()
                    )
                }
                Err(e) => return Err(e.to_string()),
            }
        }
    }
}

fn provider() -> Arc<CryptoProvider> {
    static P: OnceLock<Arc<CryptoProvider>> = OnceLock::new();
    P.get_or_init(|| Arc::new(aws_lc_rs::default_provider())).clone()
}

/// Accepts the chain of a server for now, and
/// checks the signature of the handshake.
#[derive(Debug)]
struct Later(Arc<CryptoProvider>);

impl ServerCertVerifier for Later {
    fn verify_server_cert(
        &self,
        _end: &CertificateDer<'_>,
        _more: &[CertificateDer<'_>],
        _name: &ServerName<'_>,
        _ocsp: &[u8],
        _now: UnixTime,
    ) -> Result<ServerCertVerified, Error> {
        Ok(ServerCertVerified::assertion())
    }

    fn verify_tls12_signature(
        &self,
        message: &[u8],
        cert: &CertificateDer<'_>,
        dss: &DigitallySignedStruct,
    ) -> Result<HandshakeSignatureValid, Error> {
        verify_tls12_signature(
            message,
            cert,
            dss,
            &self.0.signature_verification_algorithms,
        )
    }

    fn verify_tls13_signature(
        &self,
        message: &[u8],
        cert: &CertificateDer<'_>,
        dss: &DigitallySignedStruct,
    ) -> Result<HandshakeSignatureValid, Error> {
        verify_tls13_signature(
            message,
            cert,
            dss,
            &self.0.signature_verification_algorithms,
        )
    }

    fn supported_verify_schemes(&self) -> Vec<SignatureScheme> {
        self.0.signature_verification_algorithms.supported_schemes()
    }
}

unsafe fn bytes<'a>(p: *const u8, n: usize) -> &'a [u8] {
    if n == 0 || p.is_null() {
        &[]
    } else {
        std::slice::from_raw_parts(p, n)
    }
}

unsafe fn room<'a>(p: *mut u8, n: usize) -> &'a mut [u8] {
    if n == 0 || p.is_null() {
        &mut []
    } else {
        std::slice::from_raw_parts_mut(p, n)
    }
}

/// Copies what fits of a text and gives its whole
/// size.
unsafe fn put(text: &[u8], to: *mut u8, cap: usize) -> i64 {
    let n = text.len().min(cap);
    room(to, cap)[..n].copy_from_slice(&text[..n]);
    text.len() as i64
}

fn guard<F: FnOnce() -> i64>(f: F) -> i64 {
    catch_unwind(AssertUnwindSafe(f)).unwrap_or(FAULT)
}

/// The names of protocols, each after a byte with
/// its size.
fn protocols(b: &[u8]) -> Vec<Vec<u8>> {
    let mut out = Vec::new();
    let mut at = 0;
    while at < b.len() {
        let n = b[at] as usize;
        if at + 1 + n > b.len() {
            break;
        }
        out.push(b[at + 1..at + 1 + n].to_vec());
        at += 1 + n;
    }
    out
}

fn client(host: &[u8], alpn: &[u8]) -> Result<Session, String> {
    let host = std::str::from_utf8(host).map_err(|e| e.to_string())?;
    let name = ServerName::try_from(host.to_string())
        .map_err(|_| format!("{host} is no name of a host"))?;
    let p = provider();
    let mut config = ClientConfig::builder_with_provider(p.clone())
        .with_safe_default_protocol_versions()
        .map_err(|e| e.to_string())?
        .dangerous()
        .with_custom_certificate_verifier(Arc::new(Later(p)))
        .with_no_client_auth();
    config.alpn_protocols = protocols(alpn);
    let conn = ClientConnection::new(Arc::new(config), name)
        .map_err(|e| e.to_string())?;
    Ok(Session::new(conn.into(), false))
}

/// What a server shows, made ready once: its
/// certificates, its key, and what it speaks.
/// `None` after it was forgotten: the small box
/// itself stays, so that a late use is refused and
/// not a fault.
pub struct Setup(std::sync::Mutex<Option<Arc<ServerConfig>>>);

/// `versions` is 0 for all that are safe, 12 or 13
/// for that one alone.
fn setup(
    chain: &[u8],
    key: &[u8],
    alpn: &[u8],
    versions: u32,
) -> Result<Setup, String> {
    let chain = CertificateDer::pem_slice_iter(chain)
        .collect::<Result<Vec<_>, _>>()
        .map_err(|e| format!("the certificate: {e}"))?;
    if chain.is_empty() {
        return Err("the certificate: no certificate in the text".into());
    }
    let key = PrivateKeyDer::from_pem_slice(key)
        .map_err(|e| format!("the key: {e}"))?;
    let builder = ServerConfig::builder_with_provider(provider());
    let builder = match versions {
        12 => builder.with_protocol_versions(&[&rustls::version::TLS12]),
        13 => builder.with_protocol_versions(&[&rustls::version::TLS13]),
        _ => builder.with_safe_default_protocol_versions(),
    };
    let mut config = builder
        .map_err(|e| e.to_string())?
        .with_no_client_auth()
        .with_single_cert(chain, key)
        .map_err(|e| e.to_string())?;
    config.alpn_protocols = protocols(alpn);
    Ok(Setup(std::sync::Mutex::new(Some(Arc::new(config)))))
}

fn server_of(setup: &Setup) -> Result<Session, String> {
    let config = match setup.0.lock() {
        Ok(g) => g.clone(),
        Err(_) => None,
    };
    let config = config
        .ok_or_else(|| "the prepared identity was forgotten".to_string())?;
    let conn = ServerConnection::new(config).map_err(|e| e.to_string())?;
    Ok(Session::new(conn.into(), true))
}

fn server(chain: &[u8], key: &[u8], alpn: &[u8]) -> Result<Session, String> {
    server_of(&setup(chain, key, alpn, 0)?)
}

/// Hands a new session out, or writes why there is
/// none and gives the size of that text.
unsafe fn hand(
    made: Result<Session, String>,
    out: *mut *mut Session,
    msg: *mut u8,
    cap: usize,
) -> i64 {
    match made {
        Ok(s) => {
            *out = Box::into_raw(Box::new(s));
            0
        }
        Err(t) => put(t.as_bytes(), msg, cap).max(1),
    }
}

/// A session of a client that will talk to `host`.
/// Gives 0, or the size of the text written to
/// `msg`.
///
/// # Safety
/// The pointers are valid for their sizes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_client(
    host: *const u8,
    host_n: usize,
    alpn: *const u8,
    alpn_n: usize,
    out: *mut *mut Session,
    msg: *mut u8,
    cap: usize,
) -> i64 {
    guard(|| hand(client(bytes(host, host_n), bytes(alpn, alpn_n)), out, msg, cap))
}

/// A session of a server with its certificates and
/// its key, both as PEM.
///
/// # Safety
/// The pointers are valid for their sizes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_server(
    chain: *const u8,
    chain_n: usize,
    key: *const u8,
    key_n: usize,
    alpn: *const u8,
    alpn_n: usize,
    out: *mut *mut Session,
    msg: *mut u8,
    cap: usize,
) -> i64 {
    guard(|| {
        hand(
            server(bytes(chain, chain_n), bytes(key, key_n), bytes(alpn, alpn_n)),
            out,
            msg,
            cap,
        )
    })
}

/// What a server shows, made ready: `out` gets it.
/// `versions` is 0, 12 or 13.
///
/// # Safety
/// The pointers are valid for their sizes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_setup(
    chain: *const u8,
    chain_n: usize,
    key: *const u8,
    key_n: usize,
    alpn: *const u8,
    alpn_n: usize,
    versions: u32,
    out: *mut *mut Setup,
    msg: *mut u8,
    cap: usize,
) -> i64 {
    guard(|| {
        match setup(
            bytes(chain, chain_n),
            bytes(key, key_n),
            bytes(alpn, alpn_n),
            versions,
        ) {
            Ok(s) => {
                *out = Box::into_raw(Box::new(s));
                0
            }
            Err(t) => put(t.as_bytes(), msg, cap).max(1),
        }
    })
}

/// Forgets what `sndl_tls_setup` gave: the
/// certificates and the key are freed. Sessions
/// made of it go on, and a later use of `s` is
/// refused. May be called twice.
///
/// # Safety
/// `s` came from `sndl_tls_setup`.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_setup_free(s: *const Setup) {
    if !s.is_null() {
        let _ = catch_unwind(AssertUnwindSafe(|| {
            if let Ok(mut g) = (*s).0.lock() {
                *g = None;
            }
        }));
    }
}

/// A session of a server from a setup.
///
/// # Safety
/// `setup` came from `sndl_tls_setup`.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_server_of(
    setup: *const Setup,
    out: *mut *mut Session,
    msg: *mut u8,
    cap: usize,
) -> i64 {
    guard(|| hand(server_of(&*setup), out, msg, cap))
}

/// Ends a session and frees it.
///
/// # Safety
/// `s` came from this library and is not used again.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_free(s: *mut Session) {
    if !s.is_null() {
        let _ = catch_unwind(AssertUnwindSafe(|| drop(Box::from_raw(s))));
    }
}

/// Takes bytes that came from the peer, all of
/// them, and gives their count.
///
/// # Safety
/// `s` is a session, `p` is valid for `n` bytes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_feed(s: *mut Session, p: *const u8, n: usize) -> i64 {
    guard(|| {
        let s = &mut *s;
        let mut rest = bytes(p, n);
        let mut took = 0;
        while !rest.is_empty() {
            let k = match s.conn.read_tls(&mut rest) {
                Ok(k) => k,
                Err(e) => {
                    s.error = e.to_string();
                    return FAILED;
                }
            };
            if k == 0 {
                break;
            }
            took += k;
            if let Err(e) = s.process() {
                s.error = e;
                return FAILED;
            }
        }
        took as i64
    })
}

/// Writes bytes for the peer into `p` and gives
/// their count; 0 when there are none.
///
/// # Safety
/// `s` is a session, `p` has room for `cap` bytes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_take(s: *mut Session, p: *mut u8, cap: usize) -> i64 {
    guard(|| {
        let s = &mut *s;
        let mut to = room(p, cap);
        let mut wrote = 0;
        while s.conn.wants_write() && !to.is_empty() {
            match s.conn.write_tls(&mut to) {
                Ok(0) => break,
                Ok(k) => wrote += k,
                Err(e) => {
                    s.error = e.to_string();
                    return FAILED;
                }
            }
        }
        wrote as i64
    })
}

/// Takes data of the program to encrypt. Gives how
/// many bytes it took.
///
/// # Safety
/// `s` is a session, `p` is valid for `n` bytes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_write(s: *mut Session, p: *const u8, n: usize) -> i64 {
    guard(|| {
        let s = &mut *s;
        if !s.checked {
            return UNCHECKED;
        }
        match s.conn.writer().write(bytes(p, n)) {
            Ok(k) => k as i64,
            Err(e) => {
                s.error = e.to_string();
                FAILED
            }
        }
    })
}

/// Gives data that the peer sent: its count, 0 when
/// none is there yet, `CLOSED` when the peer closed.
///
/// # Safety
/// `s` is a session, `p` has room for `cap` bytes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_read(s: *mut Session, p: *mut u8, cap: usize) -> i64 {
    guard(|| {
        let s = &mut *s;
        if !s.checked {
            return UNCHECKED;
        }
        let to = room(p, cap);
        let n = to.len().min(s.plain.len());
        for (i, x) in s.plain.drain(..n).enumerate() {
            to[i] = x;
        }
        if n == 0 && s.closed && cap > 0 {
            CLOSED
        } else {
            n as i64
        }
    })
}

/// Says that the peer sends nothing more, as the
/// end of the connection under it.
///
/// # Safety
/// `s` is a session.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_ended(s: *mut Session) -> i64 {
    guard(|| {
        let s = &mut *s;
        let mut none: &[u8] = &[];
        let _ = s.conn.read_tls(&mut none);
        match s.process() {
            Ok(()) => 0,
            Err(e) => {
                s.error = e;
                FAILED
            }
        }
    })
}

/// The state: 1 while the handshake runs, 2 when it
/// waits for bytes of the peer, 4 when it has bytes
/// to send.
///
/// # Safety
/// `s` is a session.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_state(s: *mut Session) -> i64 {
    guard(|| {
        let s = &*s;
        (s.conn.is_handshaking() as i64)
            | (s.conn.wants_read() as i64) << 1
            | (s.conn.wants_write() as i64) << 2
    })
}

/// Tells the peer that this side sends no more.
///
/// # Safety
/// `s` is a session.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_close(s: *mut Session) -> i64 {
    guard(|| {
        (*s).conn.send_close_notify();
        0
    })
}

/// Says that the caller has checked the certificate
/// of the server.
///
/// # Safety
/// `s` is a session.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_checked(s: *mut Session) -> i64 {
    guard(|| {
        (*s).checked = true;
        0
    })
}

/// Certificate `i` of the peer's chain, as DER: its
/// size, or -1 when there is none.
///
/// # Safety
/// `s` is a session, `p` has room for `cap` bytes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_peer_cert(
    s: *mut Session,
    i: usize,
    p: *mut u8,
    cap: usize,
) -> i64 {
    guard(|| match (*s).conn.peer_certificates().and_then(|c| c.get(i)) {
        Some(c) => put(c.as_ref(), p, cap),
        None => -1,
    })
}

/// The protocol that both sides chose: its size, 0
/// when none.
///
/// # Safety
/// `s` is a session, `p` has room for `cap` bytes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_protocol(s: *mut Session, p: *mut u8, cap: usize) -> i64 {
    guard(|| put((*s).conn.alpn_protocol().unwrap_or(&[]), p, cap))
}

/// The version of TLS: 0x0304 for 1.3, 0x0303 for
/// 1.2, 0 before it is known.
///
/// # Safety
/// `s` is a session.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_version(s: *mut Session) -> i64 {
    guard(|| {
        (*s).conn
            .protocol_version()
            .map(|v| u16::from(v) as i64)
            .unwrap_or(0)
    })
}

/// The text of the last failure of a session.
///
/// # Safety
/// `s` is a session, `p` has room for `cap` bytes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_error(s: *mut Session, p: *mut u8, cap: usize) -> i64 {
    guard(|| put((*s).error.as_bytes(), p, cap))
}

/// The parts of the library with their versions, a
/// line each.
///
/// # Safety
/// `p` has room for `cap` bytes.
#[no_mangle]
pub unsafe extern "C" fn sndl_tls_parts(p: *mut u8, cap: usize) -> i64 {
    guard(|| put(include_str!("../parts.txt").as_bytes(), p, cap))
}

static DROPPED: std::sync::atomic::AtomicBool =
    std::sync::atomic::AtomicBool::new(false);

struct Mark;

impl Drop for Mark {
    fn drop(&mut self) {
        DROPPED.store(true, std::sync::atomic::Ordering::SeqCst);
    }
}

#[inline(never)]
fn fail(n: u32) -> i64 {
    let _mark = Mark;
    if std::hint::black_box(n) > 0 {
        std::panic::resume_unwind(Box::new(()));
    }
    0
}

/// A fault inside the library, for a test of a
/// build: a panic one call down, past a value
/// that is dropped on the way. Gives 1 when the
/// panic was caught at the edge and the value was
/// dropped, as every function here relies on.
#[no_mangle]
pub extern "C" fn sndl_tls_probe() -> i64 {
    DROPPED.store(false, std::sync::atomic::Ordering::SeqCst);
    let got = guard(|| fail(1));
    let dropped = DROPPED.load(std::sync::atomic::Ordering::SeqCst);
    i64::from(got == FAULT && dropped)
}

/// Certificates, each after its size in four bytes,
/// the lowest first.
fn certificates(b: &[u8]) -> Result<Vec<CertificateDer<'static>>, String> {
    let mut out = Vec::new();
    let mut at = 0;
    while at < b.len() {
        if at + 4 > b.len() {
            return Err("a list of certificates is cut off".into());
        }
        let n = u32::from_le_bytes([b[at], b[at + 1], b[at + 2], b[at + 3]]) as usize;
        at += 4;
        if at + n > b.len() {
            return Err("a list of certificates is cut off".into());
        }
        out.push(CertificateDer::from(b[at..at + n].to_vec()));
        at += n;
    }
    Ok(out)
}

/// One element of DER at the start of `b`: its tag,
/// its content, and what follows it.
fn der(b: &[u8]) -> Option<(u8, &[u8], &[u8])> {
    let tag = *b.first()?;
    let first = *b.get(1)? as usize;
    let (n, at) = if first < 0x80 {
        (first, 2)
    } else {
        let k = first & 0x7f;
        if k == 0 || k > 4 {
            return None;
        }
        let mut n = 0usize;
        for i in 0..k {
            n = n << 8 | *b.get(2 + i)? as usize;
        }
        (n, 2 + k)
    };
    if at + n > b.len() {
        return None;
    }
    Some((tag, &b[at..at + n], &b[at + n..]))
}

/// The seconds since 1970 of a time of a
/// certificate.
fn seconds(tag: u8, t: &[u8]) -> Option<i64> {
    let d = |i: usize| -> Option<i64> {
        let c = *t.get(i)?;
        if c.is_ascii_digit() {
            Some((c - b'0') as i64)
        } else {
            None
        }
    };
    let two = |i: usize| -> Option<i64> { Some(d(i)? * 10 + d(i + 1)?) };
    let (year, at) = match tag {
        0x17 => {
            let y = two(0)?;
            (if y < 50 { 2000 + y } else { 1900 + y }, 2)
        }
        0x18 => (two(0)? * 100 + two(2)?, 4),
        _ => return None,
    };
    let (month, day) = (two(at)?, two(at + 2)?);
    let (h, m, s) = (two(at + 4)?, two(at + 6)?, two(at + 8)?);
    if *t.get(at + 10)? != b'Z' || !(1..=12).contains(&month) {
        return None;
    }
    // the days since 1970, by the civil calendar
    let y = if month <= 2 { year - 1 } else { year };
    let era = y.div_euclid(400);
    let yoe = y.rem_euclid(400);
    let mp = (month + 9) % 12;
    let doy = (153 * mp + 2) / 5 + day - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    let days = era * 146097 + doe - 719468;
    Some(days * 86400 + h * 3600 + m * 60 + s)
}

/// Whether the time `now` is inside the dates of a
/// certificate.
fn in_dates(cert: &[u8], now: i64) -> Option<bool> {
    let (_, whole, _) = der(cert)?;
    let (_, tbs, _) = der(whole)?;
    let (tag, _, mut rest) = der(tbs)?;
    // the version is there or not; then the number
    if tag == 0xa0 {
        rest = der(rest)?.2;
    }
    // the algorithm, then the issuer
    rest = der(rest)?.2;
    rest = der(rest)?.2;
    let (_, validity, _) = der(rest)?;
    let (t1, from, rest) = der(validity)?;
    let (t2, to, _) = der(rest)?;
    Some(seconds(t1, from)? <= now && now <= seconds(t2, to)?)
}

fn reason(e: &Error) -> i64 {
    match e {
        Error::InvalidCertificate(c) => match c {
            CertificateError::Expired
            | CertificateError::ExpiredContext { .. }
            | CertificateError::NotValidYet
            | CertificateError::NotValidYetContext { .. } => EXPIRED,
            CertificateError::NotValidForName
            | CertificateError::NotValidForNameContext { .. } => WRONG_NAME,
            CertificateError::UnknownIssuer => UNKNOWN_ISSUER,
            CertificateError::Revoked => WITHDRAWN,
            _ => OTHER,
        },
        _ => OTHER,
    }
}

fn system() -> Result<Arc<rustls_platform_verifier::Verifier>, String> {
    static V: OnceLock<Result<Arc<rustls_platform_verifier::Verifier>, String>> =
        OnceLock::new();
    V.get_or_init(|| {
        rustls_platform_verifier::Verifier::new(provider())
            .map(Arc::new)
            .map_err(|e| e.to_string())
    })
    .clone()
}

fn check(
    only: bool,
    chain: &[u8],
    host: &[u8],
    roots: &[u8],
) -> Result<(), (i64, String)> {
    let other = |t: String| (OTHER, t);
    let chain = certificates(chain).map_err(other)?;
    let roots = certificates(roots).map_err(other)?;
    let end = chain
        .first()
        .ok_or_else(|| (OTHER, "the server showed no certificate".to_string()))?;
    let host = std::str::from_utf8(host).map_err(|e| other(e.to_string()))?;
    let name = ServerName::try_from(host.to_string())
        .map_err(|_| (WRONG_NAME, format!("{host} is no name of a host")))?;
    let now = UnixTime::now();
    // the server shows exactly a certificate that
    // the program named: the name and the dates
    // still count
    if roots.iter().any(|r| r.as_ref() == end.as_ref()) {
        let ee = webpki::EndEntityCert::try_from(end)
            .map_err(|e| other(e.to_string()))?;
        ee.verify_is_valid_for_subject_name(&name).map_err(|_| {
            (WRONG_NAME, format!("the certificate is not for {host}"))
        })?;
        return match in_dates(end.as_ref(), now.as_secs() as i64) {
            Some(true) => Ok(()),
            Some(false) => Err((
                EXPIRED,
                "the certificate is not valid today".to_string(),
            )),
            None => Err(other("the dates of the certificate are not read".into())),
        };
    }
    let r = if only {
        let mut store = RootCertStore::empty();
        for r in &roots {
            store.add(r.clone()).map_err(|e| other(e.to_string()))?;
        }
        if store.is_empty() {
            return Err((UNKNOWN_ISSUER, "no certificate is trusted".into()));
        }
        WebPkiServerVerifier::builder_with_provider(Arc::new(store), provider())
            .build()
            .map_err(|e| other(e.to_string()))?
            .verify_server_cert(end, &chain[1..], &name, &[], now)
    } else if roots.is_empty() {
        system()
            .map_err(other)?
            .verify_server_cert(end, &chain[1..], &name, &[], now)
    } else {
        rustls_platform_verifier::Verifier::new_with_extra_roots(
            roots.iter().cloned(),
            provider(),
        )
        .map_err(|e| other(e.to_string()))?
        .verify_server_cert(end, &chain[1..], &name, &[], now)
    };
    r.map(|_| ()).map_err(|e| (reason(&e), e.to_string()))
}

/// Checks the chain of a server for `host`. With
/// `only` 0 the system decides, and `roots` are
/// trusted too; with 1 only `roots` are trusted.
/// Both lists hold each certificate as DER after
/// its size in four bytes. Gives 0 when the chain
/// is trusted, else a reason from 1 to 5, and
/// writes a text to `msg` with its size in
/// `msg_n`.
///
/// # Safety
/// The pointers are valid for their sizes.
#[no_mangle]
pub unsafe extern "C" fn sndl_trust_check(
    only: u32,
    chain: *const u8,
    chain_n: usize,
    host: *const u8,
    host_n: usize,
    roots: *const u8,
    roots_n: usize,
    msg: *mut u8,
    cap: usize,
    msg_n: *mut usize,
) -> i64 {
    let r = guard(|| {
        match check(
            only != 0,
            bytes(chain, chain_n),
            bytes(host, host_n),
            bytes(roots, roots_n),
        ) {
            Ok(()) => 0,
            Err((why, text)) => {
                *msg_n = put(text.as_bytes(), msg, cap).min(cap as i64) as usize;
                why
            }
        }
    });
    if r == FAULT {
        OTHER
    } else {
        r
    }
}
