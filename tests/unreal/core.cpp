// Stands in for Unreal Engine: the same server, reader and pack code as in output/unreal/Source, with the real game at the other end.
// It serves output/unreal/Web, collects what the game sends, tells the findings as JSON when asked, and paints the scene with a simple rasteriser,
// so that a mistake in the places, axes, poses or packs is seen here and not first in the engine.
//   core <folder output/unreal> <port>     commands on stdin: stat | shot file.ppm w h | tell {json} | quit
#include "AyuConvert.h"
#include "AyuPack.h"
#include "AyuServer.h"
#include <arpa/inet.h>
#include <cmath>
#include <csignal>
#include <fcntl.h>
#include <fstream>
#include <iostream>
#include <map>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <set>
#include <sstream>
#include <sys/socket.h>
#include <thread>
#include <unistd.h>
#include <zlib.h>
using namespace Ayu;
using Bytes = std::vector<uint8_t>;

struct Posix
{
	using Socket = int;
	static bool Accept(int& L, int& S) { S = accept(L, nullptr, nullptr); if (S < 0) return false; fcntl(S, F_SETFL, O_NONBLOCK); int One = 1; setsockopt(S, IPPROTO_TCP, TCP_NODELAY, &One, sizeof One); return true; }
	static int Recv(int S, uint8_t* D, int N) { const ssize_t R = recv(S, D, N, 0); return R > 0 ? int(R) : R == 0 ? -1 : errno == EAGAIN ? 0 : -1; }
	static int Send(int S, const uint8_t* D, int N) { const ssize_t R = send(S, D, N, MSG_NOSIGNAL); return R > 0 ? int(R) : errno == EAGAIN ? 0 : -1; }
	static void Close(int S) { close(S); }
};

static std::string Text(const std::string& P) { std::ifstream F(P, std::ios::binary); std::stringstream S; S << F.rdbuf(); return S.str(); }

struct Shape { std::vector<float> V; std::vector<uint32_t> I; };
struct Copies { EKind Kind; uint32_t Geometry, Count, Stride; std::string Model; std::vector<float> D; float Tint[5]; };

struct Scene
{
	FView View{};
	std::vector<float> Lamps, Sprites, Bones;
	uint32_t BoneW = 0, BoneH = 0;
	std::map<uint32_t, Shape> Shapes;
	std::map<uint32_t, Copies> Sets;
	size_t Messages = 0, Size = 0, Biggest = 0, Bad = 0, SetMessages = 0;
	void operator=(const Scene&) = delete;
	struct Visit
	{
		Scene& S;
		void View(const FView& V) { S.View = V; }
		void Lamps(uint32_t N, const float* D) { S.Lamps.assign(D, D + N * 4); }
		void Geometry(const FGeometry& G) { S.Shapes[G.Id] = {{G.V, G.V + size_t(G.Vertices) * VertexFloats}, {G.I, G.I + G.Indices}}; }
		void Drop(uint32_t Id) { S.Shapes.erase(Id); }
		void Set(const FSet& Q) { Copies C{Q.Kind, Q.Geometry, Q.Count, Q.Stride, Q.Model, {Q.D, Q.D + size_t(Q.Count) * Q.Stride}, {}}; std::memcpy(C.Tint, Q.Tint, 20); S.Sets[Q.Id] = C; S.SetMessages++; }
		void Gone(uint32_t Id) { S.Sets.erase(Id); }
		void Bones(const FBones& B) { S.BoneW = B.Width; S.BoneH = B.Height; S.Bones.resize(size_t(B.Width) * B.Height * 4); std::memcpy(S.Bones.data() + size_t(B.Row) * B.Width * 4, B.D, size_t(B.Width) * B.Rows * 16); }
		void Sprites(const FSprites& Q) { S.Sprites.assign(Q.D, Q.D + size_t(Q.Count) * SpriteFloats); }
	};
	void Take(const Bytes& M) { Visit V{*this}; if (!Read(M.data(), M.size(), V)) Bad++; Messages++; Size += M.size(); Biggest = std::max(Biggest, M.size()); }
};

struct Models
{
	std::string Root;
	std::map<std::string, FModel> L;
	std::map<std::string, std::pair<Bytes, FPack>> P;
	const FPack& Pack(const FModel& M)
	{
		auto& Q = P[M.Pack];
		if (Q.first.empty())
		{
			const std::string Z = Text(Root + "/Web/assets/" + M.Pack + ".pack");
			if (Z.size() > 2 && uint8_t(Z[0]) == 0x1f && uint8_t(Z[1]) == 0x8b)
			{
				uint32_t N; std::memcpy(&N, Z.data() + Z.size() - 4, 4); Q.first.resize(N);
				z_stream S{}; inflateInit2(&S, 31); S.next_in = (Bytef*)Z.data(); S.avail_in = Z.size(); S.next_out = Q.first.data(); S.avail_out = N; inflate(&S, Z_FINISH); inflateEnd(&S);
			} else Q.first.assign(Z.begin(), Z.end());
			Q.second = {Q.first.data(), Q.first.size(), M.PackVertices, M.PackIndices, M.Kind == "person"};
		}
		return Q.second;
	}
};

/** Everything below works in Unreal's space, through AyuConvert.h, like the engine side does. */
struct Painter
{
	int W, H;
	std::vector<float> Z;
	Bytes Pix;
	double E[3], R[3], U[3], F[3], K;
	size_t Painted = 0, Front = 0, Back = 0;
	Painter(const FView& V, int W_, int H_) : W(W_), H(H_), Z(size_t(W_) * H_, 1e30f), Pix(size_t(W_) * H_ * 3)
	{
		Place(V.Eye, E); Direction(V.Dir, F); double Up[3]; Direction(V.Up, Up);
		R[0] = Up[1] * F[2] - Up[2] * F[1]; R[1] = Up[2] * F[0] - Up[0] * F[2]; R[2] = Up[0] * F[1] - Up[1] * F[0];     // X forward, Y right, Z up: right = up x forward in a left-handed space
		const double N = std::sqrt(R[0] * R[0] + R[1] * R[1] + R[2] * R[2]); for (double& X : R) X /= N;
		U[0] = F[1] * R[2] - F[2] * R[1]; U[1] = F[2] * R[0] - F[0] * R[2]; U[2] = F[0] * R[1] - F[1] * R[0];
		K = H / 2. / std::tan(V.Fov * M_PI / 360);
		for (size_t i = 0; i < Pix.size(); i += 3) { Pix[i] = 150; Pix[i + 1] = 190; Pix[i + 2] = 230; }
	}
	void Tri(const double* A, const double* B, const double* C, const double* N, const float* Col)
	{
		double P[3][3]; const double* V[3] = {A, B, C};
		for (int i = 0; i < 3; i++)
		{
			const double D[3] = {V[i][0] - E[0], V[i][1] - E[1], V[i][2] - E[2]}, z = D[0] * F[0] + D[1] * F[1] + D[2] * F[2];
			if (z < 10) return;
			P[i][0] = W / 2. + K * (D[0] * R[0] + D[1] * R[1] + D[2] * R[2]) / z; P[i][1] = H / 2. - K * (D[0] * U[0] + D[1] * U[1] + D[2] * U[2]) / z; P[i][2] = z;
		}
		const double Ar = (P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[1][1] - P[0][1]) * (P[2][0] - P[0][0]);
		if (std::fabs(Ar) < 1e-9) return;
		const double Look = N[0] * (A[0] - E[0]) + N[1] * (A[1] - E[1]) + N[2] * (A[2] - E[2]);      // Unreal: counter-clockwise to the eye is the front (ue-procedural-generation, "Flat quad grid")
		if (std::fabs(Look) > 1) { if ((Ar < 0) == (Look < 0)) Front++; else Back++; }
		const int X0 = std::max(0, int(std::min({P[0][0], P[1][0], P[2][0]}))), X1 = std::min(W - 1, int(std::max({P[0][0], P[1][0], P[2][0]})) + 1), Y0 = std::max(0, int(std::min({P[0][1], P[1][1], P[2][1]}))), Y1 = std::min(H - 1, int(std::max({P[0][1], P[1][1], P[2][1]})) + 1);
		const double S = .45 + .55 * std::max(0., Look < 0 ? N[0] * .4 + N[1] * .5 + N[2] * .76 : -(N[0] * .4 + N[1] * .5 + N[2] * .76));
		for (int y = Y0; y <= Y1; y++) for (int x = X0; x <= X1; x++)
		{
			const double a = ((P[1][0] - x - .5) * (P[2][1] - y - .5) - (P[1][1] - y - .5) * (P[2][0] - x - .5)) / Ar, b = ((P[2][0] - x - .5) * (P[0][1] - y - .5) - (P[2][1] - y - .5) * (P[0][0] - x - .5)) / Ar, c = 1 - a - b;
			if (a < 0 || b < 0 || c < 0) continue;
			const float z = float(1 / (a / P[0][2] + b / P[1][2] + c / P[2][2]));
			float& Q = Z[size_t(y) * W + x];
			if (z >= Q) continue;
			if (Q > 1e29f) Painted++;
			Q = z;
			for (int k = 0; k < 3; k++) Pix[(size_t(y) * W + x) * 3 + k] = uint8_t(std::min(255., 255 * std::sqrt(std::max(0., Col[k] * S))));
		}
	}
};

static const float LayerColor[35][3] = {{.75, .72, .65}, {.5, .5, .48}, {.5, .2, .1}, {.45, .2, .12}, {.35, .2, .1}, {.5, .35, .2}, {.7, .7, .7}, {.5, .5, .5}, {.05, .05, .05}, {.6, .6, .6}, {.6, .6, .6}, {.3, .2, .15}, {.1, .12, .15}, {.4, .18, .1}, {.6, .55, .45}, {.5, .5, .5}, {.8, .55, .15}, {.25, .18, .12}, {.12, .3, .06}, {.15, .32, .08}, {.25, .4, .1}, {.7, .7, .7}, {.4, .4, .4}, {.15, .2, .25}, {.25, .35, .12}, {.4, .3, .2}, {.3, .4, .12}, {.1, .1, .1}, {.5, .47, .42}, {.7, .3, .4}, {.5, .25, .15}, {.25, .17, .1}, {.6, .5, .3}, {.2, .35, .08}, {.55, .35, .25}};

static void Shot(Scene& S, Models& M, const std::string& File, int W, int H, std::ostream& Out)
{
	Painter P(S.View, W, H);
	size_t Missing = 0, Copies_ = 0; std::set<std::string> Lost;
	for (auto& [Id, C] : S.Sets)
	{
		if (C.Kind == EKind::Glow || C.Kind == EKind::Glass) continue;
		const bool Model = C.Kind == EKind::Model || C.Kind == EKind::Skin;
		if (Model && C.Model.size() > 6 && C.Model.substr(C.Model.size() - 6) == "__pane") continue;
		const FModel* Mo = nullptr; const FPack* Pk = nullptr; const Shape* Sh = nullptr;
		if (Model) { auto It = M.L.find(C.Model); if (It == M.L.end()) { Missing++; Lost.insert(C.Model); continue; } Mo = &It->second; Pk = &M.Pack(*Mo); if (!Pk->Valid()) { Missing++; Lost.insert(Mo->Pack); continue; } }
		else { auto It = S.Shapes.find(C.Geometry); if (It == S.Shapes.end()) { Missing++; continue; } Sh = &It->second; }
		for (uint32_t i = 0; i < C.Count; i++)
		{
			const float* D = C.D.data() + size_t(i) * C.Stride;
			double X[3], Y[3], Zz[3], O[3]; Axes(D, X, Y, Zz, O);
			if (Model)
			{
				const double Q[3] = {O[0] - P.E[0], O[1] - P.E[1], O[2] - P.E[2]}, z = Q[0] * P.F[0] + Q[1] * P.F[1] + Q[2] * P.F[2], d = std::sqrt(Q[0] * Q[0] + Q[1] * Q[1] + Q[2] * Q[2]);
				if (z < -3000 || d > 25000 || (z > 3000 && z < d * .45) || (d > 6000 && Mo->Levels[0].Indices < 400)) continue;
			}
			Copies_++;
			const auto Put = [&](const double* L, double* V) { for (int k = 0; k < 3; k++) V[k] = L[0] * X[k] + L[1] * Y[k] + L[2] * Zz[k] + O[k]; };
			const auto Turn = [&](const double* L, double* V) { double N = 0; for (int k = 0; k < 3; k++) { V[k] = L[0] * X[k] + L[1] * Y[k] + L[2] * Zz[k]; N += V[k] * V[k]; } N = std::sqrt(N) + 1e-12; for (int k = 0; k < 3; k++) V[k] /= N; };
			if (Model) for (const FRange& Rg : Mo->Levels)
			{
				if (!Pk->Holds(Rg)) { Missing++; Lost.insert(C.Model + " range"); continue; }
				std::vector<double> V(size_t(Rg.Vertices) * 6); std::vector<float> Col(size_t(Rg.Vertices) * 3);
				for (uint32_t v = 0; v < Rg.Vertices; v++)
				{
					FVertex T = Pk->Vertex(Rg.Vertex + v);
					if (C.Kind == EKind::Skin)
					{
						const auto At = [&](float Fr, float* Po, float* No) { for (int b = 0; b < 4; b++) { if (T.Weight[b] <= 0) continue; const float* B = S.Bones.data() + (size_t(Fr + .5f) * S.BoneW + size_t(T.Bone[b]) * 3) * 4; for (int r = 0; r < 3; r++) { Po[r] += T.Weight[b] * (B[r * 4] * T.P[0] + B[r * 4 + 1] * T.P[1] + B[r * 4 + 2] * T.P[2] + B[r * 4 + 3]); No[r] += T.Weight[b] * (B[r * 4] * T.N[0] + B[r * 4 + 1] * T.N[1] + B[r * 4 + 2] * T.N[2]); } } };
						float A[3]{}, An[3]{}, B[3]{}, Bn[3]{}; At(D[15], A, An); At(D[16], B, Bn);
						for (int k = 0; k < 3; k++) { T.P[k] = A[k] + (B[k] - A[k]) * D[17]; T.N[k] = An[k] + (Bn[k] - An[k]) * D[17]; }
					}
					double L[3], N[3]; Place(T.P, L); Direction(T.N, N); Put(L, &V[v * 6]); Turn(N, &V[v * 6 + 3]);
					const float* Lc = LayerColor[std::min<int>(T.Layer, 34)];
					for (int k = 0; k < 3; k++) Col[v * 3 + k] = C.Kind == EKind::Skin ? (T.Slot == 1 ? D[12 + k] * .6f : T.Slot == 2 ? .15f : .4f - .1f * k) : Lc[k] * T.Color[k] / 255.f * (T.Flag & 8 ? 4 : 1) * (T.Flag & 1 ? D[12 + k] : 1);
				}
				for (uint32_t t = 0; t + 2 < Rg.Indices; t += 3) { const uint32_t a = Pk->Corner(Rg, t), b = Pk->Corner(Rg, t + 1), c = Pk->Corner(Rg, t + 2); if (a >= Rg.Vertices || b >= Rg.Vertices || c >= Rg.Vertices) { Missing++; break; } P.Tri(&V[a * 6], &V[b * 6], &V[c * 6], &V[a * 6 + 3], &Col[a * 3]); }
			}
			else
			{
				const size_t Nv = Sh->V.size() / VertexFloats; std::vector<double> V(Nv * 6); std::vector<float> Col(Nv * 3);
				for (size_t v = 0; v < Nv; v++)
				{
					const float* T = Sh->V.data() + v * VertexFloats; double L[3], N[3]; Place(T, L); Direction(T + 3, N); Put(L, &V[v * 6]); Turn(N, &V[v * 6 + 3]);
					const int La = std::min(34, int(T[12] + .5f));
					for (int k = 0; k < 3; k++) Col[v * 3 + k] = C.Kind == EKind::Soil ? T[8] * LayerColor[24][k] + T[9] * LayerColor[25][k] + T[10] * LayerColor[26][k] + T[11] * LayerColor[28][k] : C.Kind == EKind::Water ? (k == 0 ? .05f : .12f) : LayerColor[La][k] * T[8 + k];
				}
				for (size_t t = 0; t + 2 < Sh->I.size(); t += 3) P.Tri(&V[Sh->I[t] * 6], &V[Sh->I[t + 1] * 6], &V[Sh->I[t + 2] * 6], &V[Sh->I[t] * 6 + 3], &Col[Sh->I[t] * 3]);
			}
		}
	}
	std::ofstream Fo(File, std::ios::binary); Fo << "P6\n" << W << " " << H << "\n255\n"; Fo.write(reinterpret_cast<const char*>(P.Pix.data()), P.Pix.size());
	Out << "{\"painted\":" << double(P.Painted) / (double(W) * H) << ",\"copies\":" << Copies_ << ",\"missing\":" << Missing << ",\"front\":" << P.Front << ",\"back\":" << P.Back << ",\"lost\":[";
	bool C = false; for (auto& L : Lost) { Out << (C ? "," : "") << '"' << L << '"'; C = true; }
	Out << "]}" << std::endl;
}

int main(int Argc, char** Argv)
{
	if (Argc < 3) return 2;
	signal(SIGPIPE, SIG_IGN);
	const std::string Root = Argv[1];
	if (Base64(Sha1("dGhlIHNhbXBsZSBub25jZQ==258EAFA5-E914-47DA-95CA-C5AB0DC85B11")) != "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=") { std::cerr << "hash\n"; return 1; }
	int L = socket(AF_INET, SOCK_STREAM, 0), One = 1; setsockopt(L, SOL_SOCKET, SO_REUSEADDR, &One, sizeof One);
	sockaddr_in A{}; A.sin_family = AF_INET; A.sin_port = htons(atoi(Argv[2])); A.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
	if (bind(L, reinterpret_cast<sockaddr*>(&A), sizeof A) || listen(L, 16)) { perror("port"); return 1; }
	fcntl(L, F_SETFL, O_NONBLOCK);
	TServer<Posix> Server; Server.Port = atoi(Argv[2]);
	Server.ReadFile = [Root](const std::string& P, Bytes& O) { std::ifstream F(Root + "/Web/" + P, std::ios::binary); if (!F) return false; O.assign(std::istreambuf_iterator<char>(F), {}); return true; };
	std::atomic<bool> Stop{false};
	std::thread Net([&] { while (!Stop) if (!Server.Pump(L)) std::this_thread::sleep_for(std::chrono::milliseconds(1)); });
	Models M{Root, {}, {}}; for (const FModel& Q : ReadModels(Text(Root + "/Setup/models.txt"))) M.L[Q.Name] = Q;
	Scene S; std::mutex Lock; std::string Last;
	std::thread Game([&] { Bytes B; std::string T; while (!Stop) { bool Any = false; { std::lock_guard<std::mutex> G(Lock); while (Server.Next(B)) { S.Take(B); Any = true; } while (Server.NextText(T)) Last = T; } if (!Any) std::this_thread::sleep_for(std::chrono::milliseconds(2)); } });
	std::cout << "ready" << std::endl;
	for (std::string Line; std::getline(std::cin, Line);)
	{
		std::stringstream Q(Line); std::string C; Q >> C;
		if (C == "quit") break;
		if (C == "tell") { Server.Tell(Line.substr(5)); std::cout << "{}" << std::endl; }
		std::lock_guard<std::mutex> G(Lock);
		if (C == "shot") { std::string F; int W, H; Q >> F >> W >> H; Shot(S, M, F, W, H, std::cout); }
		if (C == "stat")
		{
			size_t Copies_ = 0, People = 0; std::map<std::string, size_t> By; for (auto& [I, X] : S.Sets) { Copies_ += X.Count; if (X.Kind == EKind::Skin) People += X.Count; By[X.Model.empty() ? "kind" + std::to_string(int(X.Kind)) : X.Model] += X.Count; }
			std::cout << "{\"messages\":" << S.Messages << ",\"bytes\":" << S.Size << ",\"biggest\":" << S.Biggest << ",\"bad\":" << S.Bad << ",\"sets\":" << S.Sets.size() << ",\"setMessages\":" << S.SetMessages << ",\"shapes\":" << S.Shapes.size() << ",\"copies\":" << Copies_ << ",\"people\":" << People << ",\"lamps\":" << S.Lamps.size() / 4 << ",\"sprites\":" << S.Sprites.size() / SpriteFloats << ",\"bones\":[" << S.BoneW << "," << S.BoneH << "],\"eye\":[" << S.View.Eye[0] << "," << S.View.Eye[1] << "," << S.View.Eye[2] << "],\"hour\":" << S.View.Hour << ",\"night\":" << S.View.Night << ",\"grabbed\":" << S.View.Grabbed << ",\"by\":{";
			bool K = false; for (auto& [N, X] : By) { std::cout << (K ? "," : "") << '"' << N << "\":" << X; K = true; }
			std::cout << "}}" << std::endl;
		}
	}
	Stop = true; Net.join(); Game.join(); close(L);
	return 0;
}
