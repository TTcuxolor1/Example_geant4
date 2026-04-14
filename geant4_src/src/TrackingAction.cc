#include "TrackingAction.hh"

#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4VProcess.hh"

#include "RunAction.hh"

TrackingAction::TrackingAction(RunAction* runAction) : G4UserTrackingAction(), fRunAction(runAction)
{}

TrackingAction::~TrackingAction() {}

void TrackingAction::PreUserTrackingAction(const G4Track* track)
{
  TrackInfoRecord rec;

  rec.eventID = 0;
  rec.trackID = track->GetTrackID();
  rec.parentID = track->GetParentID();
  rec.particle = track->GetParticleDefinition()->GetParticleName();

  if (track->GetCreatorProcess()) {
    rec.creatorProcess = track->GetCreatorProcess()->GetProcessName();
  }
  else {
    rec.creatorProcess = "primary";
  }

  auto pos = track->GetPosition();
  rec.x0_um = pos.x() / um;
  rec.y0_um = pos.y() / um;
  rec.z0_um = pos.z() / um;

  rec.ekin0_eV = track->GetKineticEnergy() / eV;
  rec.nSteps = 0;

  fTrackMap[rec.trackID] = rec;
}

void TrackingAction::PostUserTrackingAction(const G4Track* track)
{
  auto trackID = track->GetTrackID();
  auto it = fTrackMap.find(trackID);
  if (it == fTrackMap.end()) return;

  auto& rec = it->second;

  auto pos = track->GetPosition();
  rec.x1_um = pos.x() / um;
  rec.y1_um = pos.y() / um;
  rec.z1_um = pos.z() / um;

  rec.ekin1_eV = track->GetKineticEnergy() / eV;
  rec.nSteps = track->GetCurrentStepNumber();

  fRunAction->GetTracksFile() << rec.eventID << "," << rec.trackID << "," << rec.parentID << ","
                              << rec.particle << "," << rec.creatorProcess << "," << rec.x0_um
                              << "," << rec.y0_um << "," << rec.z0_um << "," << rec.x1_um << ","
                              << rec.y1_um << "," << rec.z1_um << "," << rec.ekin0_eV << ","
                              << rec.ekin1_eV << "," << rec.nSteps << "\n";

  fTrackMap.erase(it);
}