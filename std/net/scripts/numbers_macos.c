// std/net/scripts/numbers_macos.c
// Asserts the numbers and the layouts that
// std/net/src/net/host_macos.sndl has, against the
// headers of the system. It compiles, or names what
// differs. numbers.sh runs it for each target.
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
A(AF_UNIX==1); A(AF_INET==2); A(AF_INET6==30); A(SOCK_STREAM==1); A(SOCK_DGRAM==2);
A(SOL_SOCKET==0xFFFF); A(SO_REUSEADDR==4); A(SO_ERROR==0x1007); A(SO_BROADCAST==0x20); A(SO_NOSIGPIPE==0x1022); A(MSG_PEEK==2); A(MSG_DONTWAIT==0x80);
A(IPPROTO_IP==0); A(IP_ADD_MEMBERSHIP==12); A(IPPROTO_TCP==6); A(TCP_NODELAY==1); A(IPPROTO_IPV6==41); A(IPV6_V6ONLY==27); A(IPV6_JOIN_GROUP==12);
A(EPERM==1); A(ENOENT==2); A(EINTR==4); A(EACCES==13); A(EPIPE==32); A(EAGAIN==35); A(EINPROGRESS==36); A(EMSGSIZE==40); A(EAFNOSUPPORT==47); A(EADDRINUSE==48); A(ENETUNREACH==51); A(ECONNABORTED==53); A(ECONNRESET==54); A(ETIMEDOUT==60); A(ECONNREFUSED==61); A(EHOSTUNREACH==65); A(EOPNOTSUPP==102);
A(EAI_NONAME==8); A(EAI_NODATA==7);
A(offsetof(struct addrinfo, ai_socktype)==8); A(offsetof(struct addrinfo, ai_addr)==32); A(offsetof(struct addrinfo, ai_next)==40); A(sizeof(struct addrinfo)==48);
A(sizeof(((struct sockaddr_un*)0)->sun_path)==104); A(offsetof(struct sockaddr_un, sun_path)==2);
A(ENOMEM==12); A(ENFILE==23); A(EMFILE==24); A(ENOBUFS==55); A(O_RDWR==2);
A(O_NONBLOCK==4); A(F_SETFL==4); A(F_SETFD==2); A(FD_CLOEXEC==1); A(O_RDONLY==0);
A(offsetof(struct sockaddr_in, sin_len)==0); A(offsetof(struct sockaddr_in, sin_family)==1); A(offsetof(struct sockaddr_in, sin_port)==2); A(offsetof(struct sockaddr_in, sin_addr)==4); A(sizeof(struct sockaddr_in)==16);
A(offsetof(struct sockaddr_in6, sin6_port)==2); A(offsetof(struct sockaddr_in6, sin6_addr)==8); A(offsetof(struct sockaddr_in6, sin6_scope_id)==24); A(sizeof(struct sockaddr_in6)==28);
A(sizeof(struct ip_mreq)==8); A(sizeof(struct ipv6_mreq)==20); A(sizeof(socklen_t)==4); A(sizeof(mode_t)==2); A(sizeof(uid_t)==4);
A(SHUT_WR==1); A(SHUT_RDWR==2);
int main(void){return 0;}
