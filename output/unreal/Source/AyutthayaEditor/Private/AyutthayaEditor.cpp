#include "AyuAssets.h"
#include "AyuBuildCommandlet.h"
#include "Containers/Ticker.h"
#include "Misc/MessageDialog.h"
#include "Modules/ModuleManager.h"
#include "ToolMenus.h"

int32 UAyuBuildCommandlet::Main(const FString& Params) { return AyuAssets::Build(FParse::Param(*Params, TEXT("all"))) ? 0 : 1; }

class FAyutthayaEditorModule : public IModuleInterface
{
public:
	virtual void StartupModule() override
	{
		if (!IsRunningCommandlet()) UToolMenus::RegisterStartupCallback(FSimpleMulticastDelegate::FDelegate::CreateRaw(this, &FAyutthayaEditorModule::Menu));
	}
	virtual void ShutdownModule() override
	{
		if (IsRunningCommandlet()) return;
		UToolMenus::UnRegisterStartupCallback(this);
		UToolMenus::UnregisterOwner(this);
	}

private:
	void Menu()
	{
		FToolMenuOwnerScoped Owner(this);
		FToolMenuSection& S = UToolMenus::Get()->ExtendMenu("LevelEditor.MainMenu.Tools")->FindOrAddSection("Ayutthaya");
		S.Label = FText::FromString(TEXT("Ayutthaya"));
		S.AddMenuEntry("AyuBuild", FText::FromString(TEXT("Ayutthaya: Build assets")), FText::FromString(TEXT("Makes the meshes, pictures and materials that are missing or older than the web game")), FSlateIcon(), FUIAction(FExecuteAction::CreateLambda([] { AyuAssets::Build(false); })));
		S.AddMenuEntry("AyuBuildAll", FText::FromString(TEXT("Ayutthaya: Build everything again")), FText::FromString(TEXT("Makes all assets anew")), FSlateIcon(), FUIAction(FExecuteAction::CreateLambda([] { AyuAssets::Build(true); })));

		// asks once the editor stands
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float)
		{
			const int32 N = AyuAssets::Stale();
			if (N > 0 && FMessageDialog::Open(EAppMsgType::YesNo, FText::FromString(FString::Printf(TEXT("%d assets of the game are missing or older than the web game.\n\nBuild them now? The first time takes a while; it can be stopped and goes on where it was."), N))) == EAppReturnType::Yes) AyuAssets::Build(false);
			return false;
		}), 3.f);
	}
};

IMPLEMENT_MODULE(FAyutthayaEditorModule, AyutthayaEditor)
