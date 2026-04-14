#include "SteppingAction.hh"

#include "G4Step.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4VProcess.hh"

#include "RunAction.hh"

SteppingAction::SteppingAction(RunAction* runAction) : G4UserSteppingAction(), fRunAction(runAction)
{}

SteppingAction::~SteppingAction() {}

void SteppingAction::UserSteppingAction(const G4Step* step)
{
  auto track = step->GetTrack();

  G4int eventID = 0;
  if (track->GetStep()) {
    auto pre = step->GetPreStepPoint();
    (void)pre;
  }

  G4int trackID = track->GetTrackID();
  G4int parentID = track->GetParentID();
  G4int stepNo = track->GetCurrentStepNumber();

  auto particle = track->GetParticleDefinition()->GetParticleName();

  G4String creatorProcess = "primary";
  if (track->GetCreatorProcess()) {
    creatorProcess = track->GetCreatorProcess()->GetProcessName();
  }

  G4String stepProcess = "none";
  if (step->GetPostStepPoint()->GetProcessDefinedStep()) {
    stepProcess = step->GetPostStepPoint()->GetProcessDefinedStep()->GetProcessName();
  }

  auto pos = step->GetPostStepPoint()->GetPosition();

  G4double x_um = pos.x() / um;
  G4double y_um = pos.y() / um;
  G4double z_um = pos.z() / um;

  G4double ekin_eV = step->GetPostStepPoint()->GetKineticEnergy() / eV;
  G4double edep_eV = step->GetTotalEnergyDeposit() / eV;
  G4double step_length_um = step->GetStepLength() / um;

  fRunAction->GetStepsFile() << eventID << "," << trackID << "," << parentID << "," << stepNo << ","
                             << particle << "," << creatorProcess << "," << stepProcess << ","
                             << x_um << "," << y_um << "," << z_um << "," << ekin_eV << ","
                             << edep_eV << "," << step_length_um << "\n";
}