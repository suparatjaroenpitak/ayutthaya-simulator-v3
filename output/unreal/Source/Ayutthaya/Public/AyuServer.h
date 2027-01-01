// A very small web server for the page that runs inside Unreal: hands out the files of Web/ and holds one WebSocket for the picture.
// Plain C++: the calls to the system come from the template argument (Unreal's sockets in AyuHost.cpp, POSIX in tests/unreal/core.cpp).
// Only listens on this computer, and only takes the socket of its own page.
#pragma once
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <deque>
#include <functional>
#include <memory>
#include <mutex>
#include <string>
#include <utility>
#include <vector>

namespace Ayu
{
inline std::string Sha1(const std::string& In)
{
	uint32_t H[5] = {0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0};
	std::string M = In;
	const uint64_t Bits = uint64_t(In.size()) * 8;
	M += char(0x80);
	while (M.size() % 64 != 56) M += char(0);
	for (int i = 7; i >= 0; i--) M += char((Bits >> (i * 8)) & 255);
	const auto Rol = [](uint32_t X, int N) { return (X << N) | (X >> (32 - N)); };
	for (size_t C = 0; C < M.size(); C += 64)
	{
		uint32_t W[80];
		for (int i = 0; i < 16; i++) { const uint8_t* B = reinterpret_cast<const uint8_t*>(M.data()) + C + i * 4; W[i] = (uint32_t(B[0]) << 24) | (uint32_t(B[1]) << 16) | (uint32_t(B[2]) << 8) | B[3]; }
		for (int i = 16; i < 80; i++) W[i] = Rol(W[i - 3] ^ W[i - 8] ^ W[i - 14] ^ W[i - 16], 1);
		uint32_t A = H[0], B = H[1], D = H[2], E = H[3], F = H[4];
		for (int i = 0; i < 80; i++)
		{
			const uint32_t Fn = i < 20 ? ((B & D) | (~B & E)) : i < 40 ? (B ^ D ^ E) : i < 60 ? ((B & D) | (B & E) | (D & E)) : (B ^ D ^ E);
			const uint32_t K = i < 20 ? 0x5A827999u : i < 40 ? 0x6ED9EBA1u : i < 60 ? 0x8F1BBCDCu : 0xCA62C1D6u;
			const uint32_t T = Rol(A, 5) + Fn + F + K + W[i];
			F = E; E = D; D = Rol(B, 30); B = A; A = T;
		}
		H[0] += A; H[1] += B; H[2] += D; H[3] += E; H[4] += F;
	}
	std::string O;
	for (uint32_t X : H) for (int i = 3; i >= 0; i--) O += char((X >> (i * 8)) & 255);
	return O;
}

inline std::string Base64(const std::string& In)
{
	static const char* T = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
	std::string O;
	for (size_t i = 0; i < In.size(); i += 3)
	{
		uint32_t V = 0;
		for (size_t k = 0; k < 3; k++) V = (V << 8) | (i + k < In.size() ? uint8_t(In[i + k]) : 0);
		for (size_t k = 0; k < 4; k++) O += k <= In.size() - i ? T[(V >> (18 - 6 * k)) & 63] : '=';
	}
	return O;
}

inline const char* MimeOf(const std::string& P)
{
	const auto Ends = [&P](const char* E) { const size_t N = std::strlen(E); return P.size() >= N && P.compare(P.size() - N, N, E) == 0; };
	if (Ends(".html")) return "text/html; charset=utf-8";
	if (Ends(".js") || Ends(".mjs")) return "text/javascript; charset=utf-8";
	if (Ends(".css")) return "text/css; charset=utf-8";
	if (Ends(".json") || Ends(".webmanifest")) return "application/json; charset=utf-8";
	if (Ends(".webp")) return "image/webp";
	if (Ends(".png")) return "image/png";
	if (Ends(".wasm")) return "application/wasm";
	if (Ends(".woff2")) return "font/woff2";
	return "application/octet-stream";
}

/** TNet: using Socket; static bool Accept(Listener&, Socket&); static int Recv(Socket, uint8_t*, int), Send(Socket, const uint8_t*, int) -> bytes, 0 = not now, -1 = closed; static void Close(Socket). */
template <class TNet> class TServer
{
public:
	using FBytes = std::vector<uint8_t>;
	std::function<bool(const std::string& Path, FBytes& Out)> ReadFile; // path below Web/, already checked
	int Port = 0;

	~TServer() { for (auto& C : Conns) TNet::Close(C->S); }

	/** One round: new visitors, what they ask, what they still get. true = something happened, so come back at once. */
	template <class TListener> bool Pump(TListener& L)
	{
		bool Busy = false;
		typename TNet::Socket S;
		while (TNet::Accept(L, S)) { Conns.push_back(std::make_unique<FConn>()); Conns.back()->S = S; Busy = true; }
		{
			std::lock_guard<std::mutex> K(Lock);
			for (auto& C : Conns) if (C->Web) for (const std::string& T : Say) Frame(*C, 1, T.data(), T.size());
			Say.clear();
		}
		for (size_t i = 0; i < Conns.size();)
		{
			FConn& C = *Conns[i];
			Busy |= Serve(C);
			if (C.Dead) { TNet::Close(C.S); Conns.erase(Conns.begin() + i); } else i++;
		}
		bool Web = false;
		for (auto& C : Conns) Web |= C->Web;
		Joined = Web;
		return Busy;
	}

	/** Called by the game thread. */
	bool Next(FBytes& Out) { std::lock_guard<std::mutex> K(Lock); if (Heard.empty()) return false; Out = std::move(Heard.front()); Heard.pop_front(); return true; }
	bool NextText(std::string& Out) { std::lock_guard<std::mutex> K(Lock); if (Texts.empty()) return false; Out = std::move(Texts.front()); Texts.pop_front(); return true; }
	void Tell(const std::string& Json) { std::lock_guard<std::mutex> K(Lock); if (Joined && Say.size() < 512) Say.push_back(Json); }
	bool IsJoined() const { return Joined; }

private:
	struct FConn { typename TNet::Socket S; FBytes In, Out, Msg; size_t At = 0, Sent = 0; bool Web = false, Dead = false, Last = false; uint8_t Kind = 0; };
	static constexpr size_t MaxMessage = size_t(1) << 30;

	bool Serve(FConn& C)
	{
		bool Busy = false;
		while (C.Sent < C.Out.size())
		{
			const int N = TNet::Send(C.S, C.Out.data() + C.Sent, static_cast<int>(std::min<size_t>(C.Out.size() - C.Sent, 1 << 18)));
			if (N < 0) { C.Dead = true; return true; }
			if (!N) break;
			C.Sent += N; Busy = true;
		}
		if (C.Sent && C.Sent == C.Out.size()) { C.Out.clear(); C.Sent = 0; if (C.Last) { C.Dead = true; return true; } }
		if (C.Web) { std::lock_guard<std::mutex> K(Lock); if (Heard.size() > 6) return Busy; }      // the engine is busy: let the page wait, it then leaves pictures out by itself
		if (Buf.empty()) Buf.resize(1 << 18);
		for (int k = 0; k < 64; k++)
		{
			const int N = TNet::Recv(C.S, Buf.data(), static_cast<int>(Buf.size()));
			if (N < 0) { C.Dead = true; return true; }
			if (!N) break;
			C.In.insert(C.In.end(), Buf.begin(), Buf.begin() + N); Busy = true;
			if (!C.Web && C.In.size() - C.At > 65536) { C.Dead = true; return true; }
		}
		if (Busy) { if (!C.Web) Ask(C); if (C.Web) Listen(C); }
		if (C.At == C.In.size()) { C.In.clear(); C.At = 0; } else if (C.At > (1 << 22)) { C.In.erase(C.In.begin(), C.In.begin() + C.At); C.At = 0; }
		return Busy;
	}

	static std::string Lower(std::string S) { for (char& X : S) if (X >= 'A' && X <= 'Z') X += 32; return S; }
	static std::string Header(const std::string& Head, const char* Name)
	{
		const std::string L = Lower(Head), K = std::string("\r\n") + Name + ":";
		const size_t P = L.find(K);
		if (P == std::string::npos) return {};
		size_t A = P + K.size();
		const size_t E = L.find("\r\n", A);
		while (A < E && Head[A] == ' ') A++;
		return Head.substr(A, (E == std::string::npos ? Head.size() : E) - A);
	}
	static void Put(FConn& C, const std::string& T) { C.Out.insert(C.Out.end(), T.begin(), T.end()); }
	static void Answer(FConn& C, const char* Status, const char* Type, const FBytes& Body, bool Head)
	{
		Put(C, std::string("HTTP/1.1 ") + Status + "\r\nContent-Type: " + Type + "\r\nContent-Length: " + std::to_string(Body.size()) + "\r\nCache-Control: no-cache\r\nX-Content-Type-Options: nosniff\r\n\r\n");
		if (!Head) C.Out.insert(C.Out.end(), Body.begin(), Body.end());
	}

	void Ask(FConn& C)
	{
		while (!C.Web && !C.Last)
		{
			const std::string In(reinterpret_cast<const char*>(C.In.data()) + C.At, C.In.size() - C.At);
			const size_t E = In.find("\r\n\r\n");
			if (E == std::string::npos) return;
			C.At += E + 4;
			const std::string Head = In.substr(0, E + 2);
			const size_t A = Head.find(' '), B = A == std::string::npos ? A : Head.find(' ', A + 1);
			const std::string Own = "localhost:" + std::to_string(Port), Method = A == std::string::npos ? "" : Head.substr(0, A);
			if (B == std::string::npos || (Method != "GET" && Method != "HEAD") || Header(Head, "host") != Own) { C.Last = true; Answer(C, "400 Bad Request", "text/plain", {}, false); return; }
			std::string Path = Head.substr(A + 1, B - A - 1);
			Path = Path.substr(0, Path.find_first_of("?#"));
			if (Path == "/ayu")
			{
				const std::string Key = Header(Head, "sec-websocket-key");
				if (Key.empty() || Header(Head, "origin") != "http://" + Own) { C.Last = true; Answer(C, "403 Forbidden", "text/plain", {}, false); return; }
				for (auto& O : Conns) if (O->Web && O.get() != &C) O->Dead = true;       // the page was loaded anew
				{ std::lock_guard<std::mutex> K(Lock); Heard.clear(); Texts.clear(); Texts.push_back("{\"k\":\"hello\"}"); }
				Put(C, "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + Base64(Sha1(Key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11")) + "\r\n\r\n");
				C.Web = true; Joined = true;
				return;
			}
			FBytes Body;
			std::string File = Path == "/" ? "index.html" : Path.substr(Path.empty() ? 0 : 1);
			bool Good = !File.empty();
			for (char X : File) Good &= (X >= 'a' && X <= 'z') || (X >= 'A' && X <= 'Z') || (X >= '0' && X <= '9') || X == '.' || X == '_' || X == '-' || X == '/';
			Good = Good && File[0] != '/' && File.find("..") == std::string::npos && ReadFile && ReadFile(File, Body);
			if (Good) Answer(C, "200 OK", MimeOf(File), Body, Method == "HEAD"); else Answer(C, "404 Not Found", "text/plain", {}, false);
		}
	}

	static void Frame(FConn& C, uint8_t Op, const char* D, size_t N)
	{
		C.Out.push_back(0x80 | Op);
		if (N < 126) C.Out.push_back(uint8_t(N)); else { C.Out.push_back(126); C.Out.push_back(uint8_t(N >> 8)); C.Out.push_back(uint8_t(N)); }
		C.Out.insert(C.Out.end(), D, D + N);
	}

	void Listen(FConn& C)
	{
		for (;;)
		{
			const size_t N = C.In.size() - C.At;
			uint8_t* B = C.In.data() + C.At;
			if (N < 2) return;
			uint64_t Len = B[1] & 127;
			size_t H = 2;
			if (Len == 126) { if (N < 4) return; Len = (uint64_t(B[2]) << 8) | B[3]; H = 4; }
			else if (Len == 127) { if (N < 10) return; Len = 0; for (int i = 0; i < 8; i++) Len = (Len << 8) | B[2 + i]; H = 10; }
			if (!(B[1] & 128) || Len > MaxMessage || C.Msg.size() + Len > MaxMessage) { C.Dead = true; return; }
			if (N < H + 4 + Len) return;
			const uint8_t Op = B[0] & 15, *K = B + H;
			uint8_t* D = B + H + 4;
			for (size_t i = 0; i < Len; i++) D[i] ^= K[i & 3];
			C.At += H + 4 + size_t(Len);
			if (Op == 8) { C.Dead = true; return; }
			if (Op == 9) { Frame(C, 10, reinterpret_cast<const char*>(D), size_t(std::min<uint64_t>(Len, 125))); continue; }
			if (Op == 10) continue;
			if (Op) C.Kind = Op;
			C.Msg.insert(C.Msg.end(), D, D + Len);
			if (!(B[0] & 128)) continue;
			std::lock_guard<std::mutex> G(Lock);
			if (C.Kind == 2) Heard.push_back(std::move(C.Msg)); else Texts.emplace_back(C.Msg.begin(), C.Msg.end());
			C.Msg = {};
		}
	}

	std::vector<std::unique_ptr<FConn>> Conns;
	FBytes Buf;
	std::mutex Lock;
	std::deque<FBytes> Heard;
	std::deque<std::string> Texts, Say;
	std::atomic<bool> Joined = false;
};
}
