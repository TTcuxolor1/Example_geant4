#include "RunAction.hh"

#include "G4Run.hh"
#include "G4SystemOfUnits.hh"
#include "G4Threading.hh"

RunAction::RunAction() : G4UserRunAction() {}

RunAction::~RunAction()
{
  if (fStepsFile.is_open()) fStepsFile.close();
  if (fTracksFile.is_open()) fTracksFile.close();
}

void RunAction::BeginOfRunAction(const G4Run*)
{
  fStepsFile.open("steps.csv", std::ios::out);
  fTracksFile.open("tracks.csv", std::ios::out);

  fStepsFile << "event_id,track_id,parent_id,step_no,particle,creator_process,step_process,"
             << "x_um,y_um,z_um,ekin_eV,edep_eV,step_length_um\n";

  fTracksFile << "event_id,track_id,parent_id,particle,creator_process,"
              << "x0_um,y0_um,z0_um,x1_um,y1_um,z1_um,"
              << "ekin0_eV,ekin1_eV,n_steps\n";
}

void RunAction::EndOfRunAction(const G4Run*)
{
  if (fStepsFile.is_open()) fStepsFile.close();
  if (fTracksFile.is_open()) fTracksFile.close();
}