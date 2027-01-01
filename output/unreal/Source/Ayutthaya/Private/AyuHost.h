#pragma once
#include "CoreMinimal.h"
#include "HAL/Runnable.h"
#include "AyuServer.h"

class FSocket;

/** Unreal's sockets for Ayu::TServer. */
struct FAyuNet
{
	using Socket = FSocket*;
	static bool Accept(FSocket* Listener, FSocket*& Out);
	static int Recv(FSocket* S, uint8_t* Data, int Size);
	static int Send(FSocket* S, const uint8_t* Data, int Size);
	static void Close(FSocket* S);
};

/** The little web server in a thread of its own. */
class FAyuHost : public FRunnable
{
public:
	explicit FAyuHost(const FString& InRoot) : Root(InRoot) {}
	virtual ~FAyuHost() override;

	/** Takes the port or the next free one after it. -> the address of the game, empty when nothing worked. */
	FString Open(int32 Port);
	virtual uint32 Run() override;
	virtual void Stop() override { bStop = true; }

	Ayu::TServer<FAyuNet> Server;

private:
	FString Root;
	FSocket* Listener = nullptr;
	class FRunnableThread* Thread = nullptr;
	std::atomic<bool> bStop{false};
};
