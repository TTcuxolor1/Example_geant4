#ifndef TrackingAction_h
#define TrackingAction_h 1

#include "G4UserTrackingAction.hh"
#include "globals.hh"

#include <map>

class RunAction;
class G4Track;

struct TrackInfoRecord
{
    G4int eventID = 0;
    G4int trackID = 0;
    G4int parentID = 0;
    G4String particle = "";
    G4String creatorProcess = "primary";

    G4double x0_um = 0.;
    G4double y0_um = 0.;
    G4double z0_um = 0.;

    G4double x1_um = 0.;
    G4double y1_um = 0.;
    G4double z1_um = 0.;

    G4double ekin0_eV = 0.;
    G4double ekin1_eV = 0.;

    G4int nSteps = 0;
};

class TrackingAction : public G4UserTrackingAction
{
  public:
    explicit TrackingAction(RunAction* runAction);
    virtual ~TrackingAction();

    virtual void PreUserTrackingAction(const G4Track*);
    virtual void PostUserTrackingAction(const G4Track*);

  private:
    RunAction* fRunAction;
    std::map<G4int, TrackInfoRecord> fTrackMap;
};

#endif