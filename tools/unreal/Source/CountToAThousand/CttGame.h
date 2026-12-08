// Count to a Thousand: the whole story runtime. The game mode spawns one director, which plays
// Content/Data/story_unreal.json step by step: voice lines with subtitles, objectives, interactions, fades.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Actor.h"
#include "CttGame.generated.h"

class FJsonObject;
class SWidget;
class AStaticMeshActor;

UCLASS()
class ACttGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ACttGameMode();
	virtual void StartPlay() override;
};

UCLASS()
class ACttDirector : public AActor
{
	GENERATED_BODY()
public:
	ACttDirector();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;

private:
	struct FHot { FVector Loc; FVector Ext; };
	TArray<TSharedPtr<FJsonObject>> Steps;
	TMap<FString, FHot> Hots;
	UPROPERTY() TMap<FString, TObjectPtr<AStaticMeshActor>> Figures;
	TSharedPtr<SWidget> Root;

	int32 Index = -1;
	bool bEntered = false;       // current step has run its entry action
	float Timer = 0.f;           // counts down for timed steps
	float StepTime = 0.f;        // time spent in the current step
	bool bAuto = false;          // -CttAuto: plays itself, takes screenshots, quits
	bool bWalk = false;          // -CttWalk: stair walk test
	int32 WalkLeg = 0;
	float WalkTime = 0.f, WalkLegTime = 0.f, WalkLogTime = 0.f;
	bool bDark = false;          // scene whose place is not built: screen stays black
	bool bShot = false;
	int32 ShotCount = 0;

	// what the screen shows
	float Fade = 1.f, FadeFrom = 1.f, FadeTo = 1.f, FadeDur = 0.f, FadeT = 0.f;
	FString Subtitle, Speaker, Objective, Prompt, CardTitle, CardSub, Paper, Clock, Note, Choices;
	bool bInner = false;
	float NoteTimer = 0.f, CardAlpha = 0.f;

	void LoadData();
	void BuildUi();
	void Enter(const FJsonObject& S);
	bool Done(const FJsonObject& S, float Dt);
	void Advance();
	void WalkTick(float Dt);
	void ApplyCast(const FJsonObject& S);
	bool LookingAt(const FHot& H) const;
	bool Pressed() const;
	void Log(const FString& Line) const;
};
