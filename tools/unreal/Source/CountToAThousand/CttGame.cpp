#include "CttGame.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Engine.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/PlatformMisc.h"
#include "InputCoreTypes.h"
#include "UnrealClient.h"
#include "Widgets/SOverlay.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Text/STextBlock.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Styling/CoreStyle.h"

// ---------------------------------------------------------------- game mode

ACttGameMode::ACttGameMode()
{
	static ConstructorHelpers::FClassFinder<APawn> Pawn(TEXT("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter"));
	if (Pawn.Succeeded()) { DefaultPawnClass = Pawn.Class; }
}

void ACttGameMode::StartPlay()
{
	Super::StartPlay();
	GetWorld()->SpawnActor<ACttDirector>();
}

// ---------------------------------------------------------------- director

ACttDirector::ACttDirector()
{
	PrimaryActorTick.bCanEverTick = true;
}

static TSharedPtr<FJsonObject> LoadJson(const FString& Name)
{
	FString Text;
	TSharedPtr<FJsonObject> Obj;
	if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectDir() / TEXT("Data") / Name)))
	{
		FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Obj);
	}
	return Obj;
}

static FVector Vec(const TArray<TSharedPtr<FJsonValue>>& A)
{
	return A.Num() >= 3 ? FVector(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber()) : FVector::ZeroVector;
}

void ACttDirector::LoadData()
{
	if (TSharedPtr<FJsonObject> Story = LoadJson(TEXT("story_unreal.json")))
	{
		for (const TSharedPtr<FJsonValue>& V : Story->GetArrayField(TEXT("steps"))) { Steps.Add(V->AsObject()); }
	}
	if (TSharedPtr<FJsonObject> H = LoadJson(TEXT("hotspots_unreal.json")))
	{
		for (const TSharedPtr<FJsonValue>& V : H->GetArrayField(TEXT("hotspots")))
		{
			const TSharedPtr<FJsonObject> O = V->AsObject();
			Hots.Add(O->GetStringField(TEXT("id")), FHot{ Vec(O->GetArrayField(TEXT("location"))), Vec(O->GetArrayField(TEXT("extent"))) });
		}
	}
}

void ACttDirector::Log(const FString& Line) const
{
	UE_LOG(LogTemp, Display, TEXT("CTT %s"), *Line);
	if (bAuto)
	{
		FFileHelper::SaveStringToFile(Line + LINE_TERMINATOR, *(FPaths::ProjectSavedDir() / TEXT("ctt_run.log")),
			FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
	}
}

void ACttDirector::BeginPlay()
{
	Super::BeginPlay();
	bAuto = FParse::Param(FCommandLine::Get(), TEXT("CttAuto"));
	LoadData();
	BuildUi();

	// placeholder figures: one static mesh per character, moved to where the scene needs them
	for (const TCHAR* Key : { TEXT("girl"), TEXT("small"), TEXT("peter"), TEXT("mother"), TEXT("vendor"), TEXT("psych") })
	{
		const FString Path = FString::Printf(TEXT("/Game/CTT/Assets/SM_Fig_%s.SM_Fig_%s"), Key, Key);
		if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Path))
		{
			AStaticMeshActor* A = GetWorld()->SpawnActor<AStaticMeshActor>();
			A->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
			A->GetStaticMeshComponent()->SetStaticMesh(Mesh);
			A->SetActorEnableCollision(false);
			A->SetActorHiddenInGame(true);
			Figures.Add(Key, A);
		}
	}

	FString Start;
	if (FParse::Value(FCommandLine::Get(), TEXT("CttStart="), Start))
	{
		for (int32 i = 0; i < Steps.Num(); ++i)
		{
			if (Steps[i]->GetStringField(TEXT("k")) == TEXT("chapter") && Steps[i]->GetStringField(TEXT("id")) == Start) { Index = i - 1; break; }
		}
	}
	bWalk = FParse::Param(FCommandLine::Get(), TEXT("CttWalk"));
	if (bWalk) { bAuto = true; Fade = FadeFrom = FadeTo = 0.f; Log(TEXT("walk test")); return; }
	Log(FString::Printf(TEXT("begin steps=%d hots=%d figures=%d auto=%d"), Steps.Num(), Hots.Num(), Figures.Num(), bAuto ? 1 : 0));
	Advance();
}

void ACttDirector::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Root.IsValid() && GEngine && GEngine->GameViewport) { GEngine->GameViewport->RemoveViewportWidgetContent(Root.ToSharedRef()); }
	Root.Reset();
	Super::EndPlay(Reason);
}

// ---------------------------------------------------------------- screen text

void ACttDirector::BuildUi()
{
	if (!GEngine || !GEngine->GameViewport) { return; }
	const FSlateFontInfo Body = FCoreStyle::GetDefaultFontStyle("Regular", 23);
	const FSlateFontInfo Italic = FCoreStyle::GetDefaultFontStyle("Italic", 23);
	const FSlateFontInfo Small = FCoreStyle::GetDefaultFontStyle("Regular", 17);
	const FSlateFontInfo Big = FCoreStyle::GetDefaultFontStyle("Light", 44);
	const FLinearColor Shadow(0, 0, 0, 0.85f);
	auto Txt = [](const FString& S) { return FText::FromString(S); };
	auto Vis = [](bool b) { return b ? EVisibility::HitTestInvisible : EVisibility::Collapsed; };

	TSharedRef<SOverlay> O = SNew(SOverlay).Visibility(EVisibility::HitTestInvisible)
		// black for fades
		+ SOverlay::Slot().HAlign(HAlign_Fill).VAlign(VAlign_Fill)
		[
			SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.ColorAndOpacity_Lambda([this] { return FSlateColor(FLinearColor(0, 0, 0, bDark ? 1.f : Fade)); })
		]
		// objective, top left
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(48, 40)
		[
			SNew(STextBlock).Font(Small).ShadowOffset(FVector2D(1, 1)).ShadowColorAndOpacity(Shadow)
			.ColorAndOpacity(FSlateColor(FLinearColor(0.85f, 0.85f, 0.82f, 0.9f)))
			.Text_Lambda([this, Txt] { return Txt(Objective); })
		]
		// clock, top centre
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0, 40)
		[
			SNew(STextBlock).Font(Body).ShadowOffset(FVector2D(1, 1)).ShadowColorAndOpacity(Shadow).Text_Lambda([this, Txt] { return Txt(Clock); })
		]
		// a thought noted down, top right
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(48, 40)
		[
			SNew(SBox).WidthOverride(420)
			[
				SNew(STextBlock).Font(Small).AutoWrapText(true).Justification(ETextJustify::Right).ShadowOffset(FVector2D(1, 1)).ShadowColorAndOpacity(Shadow)
				.ColorAndOpacity_Lambda([this] { return FSlateColor(FLinearColor(0.9f, 0.88f, 0.8f, FMath::Clamp(NoteTimer, 0.f, 1.f))); })
				.Text_Lambda([this, Txt] { return Txt(Note); })
			]
		]
		// chapter card
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(STextBlock).Font(Big).ColorAndOpacity_Lambda([this] { return FSlateColor(FLinearColor(1, 1, 1, CardAlpha)); }).Text_Lambda([this, Txt] { return Txt(CardTitle); })
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 14)
			[
				SNew(STextBlock).Font(Small).ColorAndOpacity_Lambda([this] { return FSlateColor(FLinearColor(0.8f, 0.8f, 0.8f, CardAlpha)); }).Text_Lambda([this, Txt] { return Txt(CardSub); })
			]
		]
		// a sheet of paper held up to read
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBox).WidthOverride(560).Visibility_Lambda([this, Vis] { return Vis(!Paper.IsEmpty()); })
			[
				SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(FSlateColor(FLinearColor(0.93f, 0.91f, 0.85f, 1.f))).Padding(36)
				[
					SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Regular", 17)).AutoWrapText(true).ColorAndOpacity(FSlateColor(FLinearColor(0.08f, 0.08f, 0.09f, 1.f)))
					.Text_Lambda([this, Txt] { return Txt(Paper); })
				]
			]
		]
		// interaction prompt and choices, lower centre
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 230)
		[
			SNew(STextBlock).Font(Body).Justification(ETextJustify::Center).ShadowOffset(FVector2D(1, 1)).ShadowColorAndOpacity(Shadow)
			.Text_Lambda([this, Txt] { return Txt(!Choices.IsEmpty() ? Choices : Prompt); })
		]
		// subtitles
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 90)
		[
			SNew(SBox).WidthOverride(980)
			[
				SNew(STextBlock).AutoWrapText(true).Justification(ETextJustify::Center).ShadowOffset(FVector2D(1, 1)).ShadowColorAndOpacity(Shadow)
				.Font_Lambda([this, Body, Italic] { return bInner ? Italic : Body; })
				.Text_Lambda([this, Txt] { return Txt(Speaker.IsEmpty() || Subtitle.IsEmpty() ? Subtitle : Speaker + TEXT(":  ") + Subtitle); })
			]
		]
		// crosshair dot
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBox).WidthOverride(4).HeightOverride(4)
			[
				SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush")).ColorAndOpacity(FSlateColor(FLinearColor(1, 1, 1, 0.45f)))
			]
		];
	Root = O;
	GEngine->GameViewport->AddViewportWidgetContent(O, 50);
}

// ---------------------------------------------------------------- helpers

bool ACttDirector::Pressed() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	return PC && (PC->WasInputKeyJustPressed(EKeys::E) || PC->WasInputKeyJustPressed(EKeys::LeftMouseButton) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom));
}

bool ACttDirector::LookingAt(const FHot& H) const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC) { return false; }
	FVector Eye; FRotator Rot;
	PC->GetPlayerViewPoint(Eye, Rot);
	const FVector Dir = Rot.Vector();
	const FBox Box(H.Loc - H.Ext - FVector(18), H.Loc + H.Ext + FVector(18));
	const FVector End = Eye + Dir * 260.f;
	return Box.IsInside(Eye) || FMath::LineBoxIntersection(Box, Eye, End, End - Eye);
}

void ACttDirector::ApplyCast(const FJsonObject& S)
{
	const TSharedPtr<FJsonObject>* C = nullptr;
	if (!S.TryGetObjectField(TEXT("cast"), C)) { return; }
	for (auto& Pair : Figures)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if ((*C)->TryGetArrayField(Pair.Key, A) && A->Num() >= 4)
		{
			Pair.Value->SetActorLocationAndRotation(Vec(*A), FRotator(0.0, (*A)[3]->AsNumber(), 0.0));
			Pair.Value->SetActorHiddenInGame(false);
		}
		else { Pair.Value->SetActorHiddenInGame(true); }
	}
}

// ---------------------------------------------------------------- steps

void ACttDirector::Advance()
{
	++Index; bEntered = false; StepTime = 0.f; Timer = 0.f; bShot = false;
	if (Index >= Steps.Num())
	{
		Log(TEXT("END"));
		if (bAuto) { FPlatformMisc::RequestExit(false); }
		SetActorTickEnabled(false);
	}
}

void ACttDirector::Enter(const FJsonObject& S)
{
	const FString K = S.GetStringField(TEXT("k"));
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const float Speed = bAuto ? 0.05f : 1.f;

	if (K == TEXT("chapter")) { Log(TEXT("chapter ") + S.GetStringField(TEXT("id"))); Objective.Reset(); Paper.Reset(); Clock.Reset(); Prompt.Reset(); Choices.Reset(); }
	else if (K == TEXT("card")) { CardTitle = S.GetStringField(TEXT("t")); CardSub = S.GetStringField(TEXT("s")); Timer = (float)S.GetNumberField(TEXT("ms")) / 1000.f * Speed; }
	else if (K == TEXT("say"))
	{
		ApplyCast(S);
		const FString Id = S.GetStringField(TEXT("id"));
		Speaker = S.GetStringField(TEXT("who")); Subtitle = S.GetStringField(TEXT("t")); bInner = S.GetBoolField(TEXT("inner"));
		float Dur = FMath::Max(1.6f, Subtitle.Len() * 0.06f);
		if (USoundBase* Snd = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/CTT/VO/VO_%s.VO_%s"), *Id, *Id)))
		{
			if (!bAuto) { UGameplayStatics::PlaySound2D(this, Snd); }
			Dur = Snd->GetDuration();
		}
		else { Log(TEXT("missing voice ") + Id); }
		Timer = (Dur + 0.35f) * Speed;
	}
	else if (K == TEXT("objective")) { Objective = S.GetStringField(TEXT("t")); }
	else if (K == TEXT("clock")) { Clock = S.GetStringField(TEXT("t")); }
	else if (K == TEXT("paper")) { Paper = S.GetStringField(TEXT("t")); }
	else if (K == TEXT("note"))
	{
		FString Truth;
		Note = S.GetStringField(TEXT("t"));
		if (S.TryGetStringField(TEXT("truth"), Truth)) { Note += TEXT("\n") + Truth; }
		NoteTimer = 5.f;
	}
	else if (K == TEXT("fade")) { FadeFrom = Fade; FadeTo = S.GetBoolField(TEXT("on")) ? 1.f : 0.f; FadeDur = FMath::Max(0.01f, (float)S.GetNumberField(TEXT("ms")) / 1000.f * Speed); FadeT = 0.f; }
	else if (K == TEXT("cut")) { Fade = FadeTo = S.GetBoolField(TEXT("on")) ? 1.f : 0.f; FadeT = FadeDur = 0.f; }
	else if (K == TEXT("wait")) { Timer = (float)S.GetNumberField(TEXT("ms")) / 1000.f * Speed; }
	else if (K == TEXT("teleport"))
	{
		bDark = S.GetBoolField(TEXT("dark"));
		if (!bDark && Pawn)
		{
			Pawn->SetActorLocation(Vec(S.GetArrayField(TEXT("loc"))), false, nullptr, ETeleportType::TeleportPhysics);
			PC->SetControlRotation(FRotator(0.0, S.GetNumberField(TEXT("yaw")), 0.0));
		}
	}
	else if (K == TEXT("move")) { if (PC) { PC->ResetIgnoreMoveInput(); PC->SetIgnoreMoveInput(!S.GetBoolField(TEXT("on")) || bDark); } }
	else if (K == TEXT("use"))
	{
		ApplyCast(S);
		Log(FString::Printf(TEXT("use %s (%s)"), *S.GetStringField(TEXT("hot")), *S.GetStringField(TEXT("t"))));
		const FHot* H = Hots.Find(S.GetStringField(TEXT("hot")));
		if (bAuto && H && !bDark && Pawn)
		{
			// stand in front of the thing and look at it, so the screenshot shows what the player would see
			FVector Stand = H->Loc + FVector(0, 0, 0); FVector From = Pawn->GetActorLocation();
			FVector Flat = (From - H->Loc); Flat.Z = 0; if (Flat.IsNearlyZero()) { Flat = FVector(-1, 0, 0); }
			Stand = H->Loc + Flat.GetSafeNormal() * 150.f; Stand.Z = (H->Loc.Z > 250.f ? 280.f : 0.f) + 100.f;
			Pawn->SetActorLocation(Stand, false, nullptr, ETeleportType::TeleportPhysics);
			PC->SetControlRotation((H->Loc - (Stand + FVector(0, 0, 60))).Rotation());
			Timer = 1.6f;
		}
	}
	else if (K == TEXT("press")) { Prompt = TEXT("[E]  ") + S.GetStringField(TEXT("t")); }
	else if (K == TEXT("reach")) { Objective = S.GetStringField(TEXT("t")); Log(TEXT("reach ") + Objective); }
	else if (K == TEXT("choice"))
	{
		const TArray<TSharedPtr<FJsonValue>>& Opts = S.GetArrayField(TEXT("opts"));
		for (int32 i = 0; i < Opts.Num(); ++i) { Choices += FString::Printf(TEXT("[%d]  %s\n"), i + 1, *Opts[i]->AsString()); }
		Timer = 0.1f;
	}
}

bool ACttDirector::Done(const FJsonObject& S, float Dt)
{
	const FString K = S.GetStringField(TEXT("k"));
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;

	if (K == TEXT("card"))
	{
		const float Total = FMath::Max(0.01f, (float)S.GetNumberField(TEXT("ms")) / 1000.f * (bAuto ? 0.05f : 1.f));
		CardAlpha = FMath::Clamp(FMath::Min(StepTime / 0.6f, (Total - StepTime) / 0.6f), 0.f, 1.f);
		if (StepTime >= Total) { CardAlpha = 0.f; CardTitle.Reset(); CardSub.Reset(); return true; }
		return false;
	}
	if (K == TEXT("say")) { if (StepTime >= Timer) { Subtitle.Reset(); Speaker.Reset(); return true; } return false; }
	if (K == TEXT("wait")) { return StepTime >= Timer; }
	if (K == TEXT("fade")) { return FadeT >= FadeDur; }
	if (K == TEXT("use"))
	{
		const FHot* H = Hots.Find(S.GetStringField(TEXT("hot")));
		if (bAuto)
		{
			if (H && !bDark && !bShot && StepTime >= 1.2f)
			{
				bShot = true;
				FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("ctt_shots/%03d_%s.png"), ++ShotCount, *S.GetStringField(TEXT("hot"))), true, false);
			}
			if (StepTime >= Timer) { Prompt.Reset(); return true; }
			Prompt = TEXT("[E]  ") + S.GetStringField(TEXT("t"));
			return false;
		}
		const bool bCan = bDark || !H || LookingAt(*H);
		Prompt = bCan ? TEXT("[E]  ") + S.GetStringField(TEXT("t")) : FString();
		if (bCan && Pressed()) { Prompt.Reset(); return true; }
		return false;
	}
	if (K == TEXT("press")) { if (bAuto || Pressed()) { Prompt.Reset(); return true; } return false; }
	if (K == TEXT("reach"))
	{
		const bool bUp = S.GetBoolField(TEXT("up"));
		if (bAuto && Pawn) { Pawn->SetActorLocation(bUp ? FVector(180, 400, 380) : FVector(190, 270, 100), false, nullptr, ETeleportType::TeleportPhysics); }
		if (Pawn && ((Pawn->GetActorLocation().Z > 250.f) == bUp)) { Objective.Reset(); return true; }
		return false;
	}
	if (K == TEXT("choice"))
	{
		const int32 N = S.GetArrayField(TEXT("opts")).Num();
		bool bPicked = bAuto && StepTime > 0.1f;
		if (PC)
		{
			const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four };
			for (int32 i = 0; i < FMath::Min(N, 4); ++i) { bPicked |= PC->WasInputKeyJustPressed(Keys[i]); }
		}
		if (bPicked) { Choices.Reset(); return true; }
		return false;
	}
	return true;   // everything else is instant
}

// -CttWalk: walks the pawn with real movement input up and down the stairs, so a blocked route shows up without a human.
void ACttDirector::WalkTick(float Dt)
{
	static const FVector Route[] = {
		FVector(220, 300, 100), FVector(150, 70, 100), FVector(65, 70, 100), FVector(65, 455, 380), FVector(300, 455, 380),
		FVector(65, 455, 380), FVector(65, 70, 100), FVector(150, 70, 100), FVector(220, 300, 100) };
	const int32 Count = UE_ARRAY_COUNT(Route);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn) { return; }
	WalkTime += Dt;
	if (WalkLeg == 0) { Pawn->SetActorLocation(Route[0], false, nullptr, ETeleportType::TeleportPhysics); WalkLeg = 1; WalkLegTime = 0.f; return; }
	const FVector P = Pawn->GetActorLocation();
	WalkLegTime += Dt;
	bool bFail = WalkLegTime > 25.f;
	if (WalkLeg < Count && !bFail)
	{
		FVector To = Route[WalkLeg] - P; To.Z = 0.f;
		if (To.Size() < 25.f)
		{
			const bool bHeight = FMath::Abs(P.Z - Route[WalkLeg].Z) < 60.f;
			Log(FString::Printf(TEXT("walk leg %d reached at %.0f %.0f %.0f %s"), WalkLeg, P.X, P.Y, P.Z, bHeight ? TEXT("ok") : TEXT("WRONG HEIGHT")));
			if (!bHeight) { bFail = true; }
			if (WalkLeg == 3 || WalkLeg == 4) { FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("ctt_shots/walk_%d.png"), WalkLeg), true, false); }
			++WalkLeg; WalkLegTime = 0.f;
		}
		else
		{
			const FVector Dir = To.GetSafeNormal();
			PC->SetControlRotation(FRotator(-10.f, Dir.Rotation().Yaw, 0.f));
			Pawn->AddMovementInput(Dir, 1.f);
			WalkLogTime += Dt;
			if (WalkLogTime > 1.f) { WalkLogTime = 0.f; Log(FString::Printf(TEXT("walk leg %d at %.0f %.0f %.0f"), WalkLeg, P.X, P.Y, P.Z)); }
		}
	}
	if (bFail) { Log(FString::Printf(TEXT("WALK FAIL leg %d stuck at %.0f %.0f %.0f"), WalkLeg, P.X, P.Y, P.Z)); }
	else if (WalkLeg >= Count) { Log(FString::Printf(TEXT("WALK OK in %.0f s"), WalkTime)); }
	if (bFail || WalkLeg >= Count) { bWalk = false; SetActorTickEnabled(false); FPlatformMisc::RequestExit(false); }
}

void ACttDirector::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bWalk) { WalkTick(Dt); return; }
	if (FadeT < FadeDur) { FadeT = FMath::Min(FadeDur, FadeT + Dt); Fade = FMath::Lerp(FadeFrom, FadeTo, FMath::SmoothStep(0.f, 1.f, FadeT / FadeDur)); }
	else { Fade = FadeTo; }
	if (NoteTimer > 0.f) { NoteTimer -= Dt; if (NoteTimer <= 0.f) { Note.Reset(); } }

	// run instant steps in a row, stop at the first one that takes time
	for (int32 Guard = 0; Guard < 64 && Index < Steps.Num(); ++Guard)
	{
		const FJsonObject& S = *Steps[Index];
		if (!bEntered) { Enter(S); bEntered = true; }
		else { StepTime += Dt; }
		if (!Done(S, Dt)) { break; }
		Advance();
	}
}
