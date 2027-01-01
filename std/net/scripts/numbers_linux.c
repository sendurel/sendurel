// std/net/scripts/numbers_linux.c
// Asserts the numbers and the layouts that
// std/net/src/net/host_linux.sndl has, against the
// headers of the system. It compiles, or names what
// differs. numbers.sh runs it for each target.
#define _GNU_SOURCE
#include <sys/types.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <netdb.h>
#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#define A(x) _Static_assert(x, #x)
A(offsetof(struct addrinfo, ai_socktype)==8); A(offsetof(struct addrinfo, ai_addr)==24); A(offsetof(struct addrinfo, ai_next)==40); A(sizeof(struct addrinfo)==48);
A(sizeof(((struct sockaddr_un*)0)->sun_path)==108); A(offsetof(struct sockaddr_un, sun_path)==2);
A((SOCK_NONBLOCK|SOCK_CLOEXEC)==0x80800); A((O_RDONLY|O_NONBLOCK)==0x800); A(ENXIO==6);
A(offsetof(struct ucred, uid)==4); A(sizeof(struct ucred)==12); A(EAI_NONAME==-2); A(EAI_NODATA==-5);
A(SO_PEERCRED==17); A(MSG_NOSIGNAL==0x4000); A(MSG_PEEK==2); A(MSG_DONTWAIT==0x40); A(IPV6_JOIN_GROUP==20); A(IP_ADD_MEMBERSHIP==35); A(IPV6_V6ONLY==26);
A(ENOMEM==12); A(ENFILE==23); A(EMFILE==24); A(ENOBUFS==105); A(EPROTO==71); A(ENETDOWN==100); A(ENOPROTOOPT==92); A(EHOSTDOWN==112); A(ENONET==64); A(EOPNOTSUPP==95); A(O_RDWR==2);
A(EAGAIN==11); A(EINPROGRESS==115); A(ECONNREFUSED==111); A(EADDRINUSE==98); A(EMSGSIZE==90); A(EAFNOSUPPORT==97); A(ECONNABORTED==103); A(ECONNRESET==104); A(ETIMEDOUT==110); A(EHOSTUNREACH==113); A(ENETUNREACH==101);
A(offsetof(struct sockaddr_in6, sin6_scope_id)==24); A(sizeof(struct sockaddr_in6)==28); A(sizeof(struct ipv6_mreq)==20);
int main(void){return 0;}
