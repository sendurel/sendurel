// std/net/scripts/numbers_windows.c
// Asserts the numbers and the layouts that
// std/net/src/net/host_windows.sndl has, against the
// headers of the system. It compiles, or names what
// differs. numbers.sh runs it for each target.
#include <winsock2.h>
#include <ws2tcpip.h>
#include <afunix.h>
#include <windows.h>
#include <stddef.h>
#define A(x) _Static_assert(x, #x)
A(AF_UNIX==1); A(AF_INET==2); A(AF_INET6==23); A(SOCK_STREAM==1); A(SOCK_DGRAM==2);
A(SOL_SOCKET==0xFFFF); A(SO_EXCLUSIVEADDRUSE==-5); A(SO_BROADCAST==0x20);
A(IPPROTO_IP==0); A(IP_ADD_MEMBERSHIP==12); A(IPPROTO_TCP==6); A(TCP_NODELAY==1); A(IPPROTO_IPV6==41); A(IPV6_V6ONLY==27); A(IPV6_JOIN_GROUP==12);
A((long)FIONBIO==-2147195266);
A(FD_READ==1); A(FD_ACCEPT==8); A(FD_CONNECT==16); A(FD_CLOSE==32); A(FD_CONNECT_BIT==4);
A(offsetof(WSANETWORKEVENTS, iErrorCode)==4); A(sizeof(WSANETWORKEVENTS)==44);
A(ERROR_FILE_NOT_FOUND==2); A(ERROR_ACCESS_DENIED==5); A(ERROR_INVALID_HANDLE==6); A(ERROR_HANDLE_EOF==38); A(ERROR_NETNAME_DELETED==64); A(ERROR_BROKEN_PIPE==109); A(ERROR_PIPE_BUSY==231); A(ERROR_NO_DATA==232); A(ERROR_PIPE_NOT_CONNECTED==233); A(ERROR_PIPE_CONNECTED==535); A(ERROR_OPERATION_ABORTED==995); A(ERROR_IO_INCOMPLETE==996); A(ERROR_IO_PENDING==997); A(ERROR_PORT_UNREACHABLE==1234);
A(WSAEACCES==10013); A(WSAEWOULDBLOCK==10035); A(WSAEMSGSIZE==10040); A(WSAEAFNOSUPPORT==10047); A(WSAEADDRINUSE==10048); A(MSG_PEEK==2); A(offsetof(fd_set, fd_array)==8); A(sizeof(struct timeval)==8); A(WSAEMFILE==10024); A(WSAENOBUFS==10055); A(WSAENETUNREACH==10051); A(WSAECONNABORTED==10053); A(WSAECONNRESET==10054); A(WSAETIMEDOUT==10060); A(WSAECONNREFUSED==10061); A(WSAEHOSTUNREACH==10065); A(WSAHOST_NOT_FOUND==11001); A(WSANO_DATA==11004);
A(offsetof(struct addrinfo, ai_socktype)==8); A(offsetof(struct addrinfo, ai_addr)==32); A(offsetof(struct addrinfo, ai_next)==40); A(sizeof(struct addrinfo)==48);
A(sizeof(((struct sockaddr_un*)0)->sun_path)==108); A(offsetof(struct sockaddr_un, sun_path)==2);
A(FILE_ATTRIBUTE_REPARSE_POINT==0x400); A(INVALID_FILE_ATTRIBUTES==0xFFFFFFFF);
A((GENERIC_READ|GENERIC_WRITE)==0xC0000000); A(OPEN_EXISTING==3);
A((FILE_FLAG_OVERLAPPED|SECURITY_SQOS_PRESENT|SECURITY_IDENTIFICATION)==0x40110000);
A((PIPE_ACCESS_DUPLEX|FILE_FLAG_OVERLAPPED)==0x40000003); A(FILE_FLAG_FIRST_PIPE_INSTANCE==0x00080000);
A((PIPE_TYPE_BYTE|PIPE_READMODE_BYTE|PIPE_WAIT|PIPE_REJECT_REMOTE_CLIENTS)==8); A(PIPE_UNLIMITED_INSTANCES==255);
A(sizeof(OVERLAPPED)==32); A(offsetof(OVERLAPPED, hEvent)==24); A(sizeof(WSADATA)<=512);
A(offsetof(struct sockaddr_in, sin_family)==0); A(offsetof(struct sockaddr_in, sin_port)==2); A(offsetof(struct sockaddr_in, sin_addr)==4); A(sizeof(struct sockaddr_in)==16);
A(offsetof(struct sockaddr_in6, sin6_port)==2); A(offsetof(struct sockaddr_in6, sin6_addr)==8); A(offsetof(struct sockaddr_in6, sin6_scope_id)==24); A(sizeof(struct sockaddr_in6)==28);
A(sizeof(struct ip_mreq)==8); A(sizeof(struct ipv6_mreq)==20); A(SD_SEND==1); A(sizeof(SOCKET)==8); A(sizeof(long)==4); A(INVALID_SOCKET==(SOCKET)~0);
int main(void){return 0;}
