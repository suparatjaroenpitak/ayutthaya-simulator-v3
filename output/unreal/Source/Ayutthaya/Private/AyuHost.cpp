#include "AyuHost.h"
#include "HAL/PlatformProcess.h"
#include "HAL/RunnableThread.h"
#include "IPAddress.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "SocketSubsystem.h"
#include "Sockets.h"

static ISocketSubsystem* Sockets() { return ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM); }

bool FAyuNet::Accept(FSocket* Listener, FSocket*& Out)
{
	bool bPending = false;
	if (!Listener->HasPendingConnection(bPending) || !bPending) return false;
	Out = Listener->Accept(TEXT("Ayutthaya page"));
	if (!Out) return false;
	Out->SetNonBlocking(true);
	Out->SetNoDelay(true);
	return true;
}

int FAyuNet::Recv(FSocket* S, uint8_t* Data, int Size)
{
	int32 N = 0;
	if (S->Recv(Data, Size, N)) return N > 0 ? N : 0;
	return Sockets()->GetLastErrorCode() == SE_EWOULDBLOCK ? 0 : -1;
}

int FAyuNet::Send(FSocket* S, const uint8_t* Data, int Size)
{
	int32 N = 0;
	if (S->Send(Data, Size, N)) return N > 0 ? N : 0;
	return Sockets()->GetLastErrorCode() == SE_EWOULDBLOCK ? 0 : -1;
}

void FAyuNet::Close(FSocket* S)
{
	S->Close();
	Sockets()->DestroySocket(S);
}

FString FAyuHost::Open(int32 Port)
{
	for (int32 P = Port; P < Port + 8; P++)
	{
		FSocket* S = Sockets()->CreateSocket(NAME_Stream, TEXT("Ayutthaya server"), false);
		if (!S) return FString();
		TSharedRef<FInternetAddr> Addr = Sockets()->CreateInternetAddr();
		bool bValid = false;
		Addr->SetIp(TEXT("127.0.0.1"), bValid);          // this computer only
		Addr->SetPort(P);
		if (bValid && S->Bind(*Addr) && S->Listen(16))
		{
			S->SetNonBlocking(true);
			Listener = S;
			Server.Port = P;
			const FString Web = Root;
			Server.ReadFile = [Web](const std::string& Path, std::vector<uint8_t>& Out)
			{
				TArray<uint8> Bytes;
				if (!FFileHelper::LoadFileToArray(Bytes, *FPaths::Combine(Web, UTF8_TO_TCHAR(Path.c_str())), FILEREAD_Silent)) return false;
				Out.assign(Bytes.GetData(), Bytes.GetData() + Bytes.Num());
				return true;
			};
			Thread = FRunnableThread::Create(this, TEXT("AyutthayaServer"), 0, TPri_AboveNormal);
			return FString::Printf(TEXT("http://localhost:%d/?ue=1"), P);
		}
		S->Close();
		Sockets()->DestroySocket(S);
	}
	return FString();
}

uint32 FAyuHost::Run()
{
	while (!bStop) if (!Server.Pump(Listener)) FPlatformProcess::Sleep(.001f);
	return 0;
}

FAyuHost::~FAyuHost()
{
	bStop = true;
	if (Thread) { Thread->WaitForCompletion(); delete Thread; }
	if (Listener) { Listener->Close(); Sockets()->DestroySocket(Listener); }
}
