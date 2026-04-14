#include "ActionInitialization.hh"

#include "PrimaryGeneratorAction.hh"
#include "RunAction.hh"
#include "SteppingAction.hh"
#include "TrackingAction.hh"

ActionInitialization::ActionInitialization() : G4VUserActionInitialization() {}

ActionInitialization::~ActionInitialization() {}

void ActionInitialization::BuildForMaster() const
{
  SetUserAction(new RunAction);
}

void ActionInitialization::Build() const
{
  auto runAction = new RunAction;
  SetUserAction(runAction);

  SetUserAction(new PrimaryGeneratorAction);
  SetUserAction(new SteppingAction(runAction));
  SetUserAction(new TrackingAction(runAction));
}