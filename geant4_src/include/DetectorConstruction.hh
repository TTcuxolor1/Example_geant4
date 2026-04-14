#ifndef DetectorConstruction_h
#define DetectorConstruction_h 1

#include "G4VUserDetectorConstruction.hh"
#include "globals.hh"

class G4VPhysicalVolume;
class G4LogicalVolume;
class G4Material;

class DetectorConstruction : public G4VUserDetectorConstruction
{
  public:
    DetectorConstruction();
    virtual ~DetectorConstruction();

    virtual G4VPhysicalVolume* Construct();

    // Эти методы нужны, потому что их вызывает DetectorMessenger
    void SetMaterial(const G4String& materialName);
    void MaterialWithDensity(const G4String& materialName, G4double density);
    void SetSize(G4double value);

  private:
    void DefineMaterials();

  private:
    G4Material* fWorldMaterial;
    G4Material* fTargetMaterial;

    G4double fTargetHalfSize;
    G4double fWorldHalfSize;
};

#endif