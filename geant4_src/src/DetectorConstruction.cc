#include "DetectorConstruction.hh"

#include "G4Box.hh"
#include "G4Colour.hh"
#include "G4LogicalVolume.hh"
#include "G4Material.hh"
#include "G4NistManager.hh"
#include "G4PVPlacement.hh"
#include "G4RunManager.hh"
#include "G4StateManager.hh"
#include "G4SystemOfUnits.hh"
#include "G4VPhysicalVolume.hh"
#include "G4VisAttributes.hh"

DetectorConstruction::DetectorConstruction()
  : G4VUserDetectorConstruction(),
    fWorldMaterial(nullptr),
    fTargetMaterial(nullptr),
    fTargetHalfSize(50.0 * um),
    fWorldHalfSize(500.0 * um)
{
  DefineMaterials();
}

DetectorConstruction::~DetectorConstruction() {}

void DetectorConstruction::DefineMaterials()
{
  G4NistManager* nist = G4NistManager::Instance();

  fWorldMaterial = nist->FindOrBuildMaterial("G4_AIR");
  fTargetMaterial = nist->FindOrBuildMaterial("G4_WATER");
}

G4VPhysicalVolume* DetectorConstruction::Construct()
{
  // World
  G4Box* solidWorld = new G4Box("World", fWorldHalfSize, fWorldHalfSize, fWorldHalfSize);

  G4LogicalVolume* logicWorld = new G4LogicalVolume(solidWorld, fWorldMaterial, "World");

  G4VPhysicalVolume* physWorld =
    new G4PVPlacement(nullptr, G4ThreeVector(), logicWorld, "World", nullptr, false, 0, true);

  // Target
  G4Box* solidTarget = new G4Box("Target", fTargetHalfSize, fTargetHalfSize, fTargetHalfSize);

  G4LogicalVolume* logicTarget = new G4LogicalVolume(solidTarget, fTargetMaterial, "Target");

  new G4PVPlacement(nullptr, G4ThreeVector(), logicTarget, "Target", logicWorld, false, 0, true);

  // Visualization
  logicWorld->SetVisAttributes(G4VisAttributes::GetInvisible());

  G4VisAttributes* targetVis = new G4VisAttributes(G4Colour(0.0, 0.0, 1.0));
  targetVis->SetVisibility(true);
  targetVis->SetForceSolid(true);
  logicTarget->SetVisAttributes(targetVis);

  return physWorld;
}

void DetectorConstruction::SetMaterial(const G4String& materialName)
{
  G4Material* material = G4NistManager::Instance()->FindOrBuildMaterial(materialName);
  if (material) {
    fTargetMaterial = material;
  }

  if (G4StateManager::GetStateManager()->GetCurrentState() != G4State_PreInit) {
    G4RunManager::GetRunManager()->ReinitializeGeometry();
  }
}

void DetectorConstruction::MaterialWithDensity(const G4String& materialName, G4double density)
{
  G4Material* baseMaterial = G4NistManager::Instance()->FindOrBuildMaterial(materialName);
  if (!baseMaterial) {
    return;
  }

  G4String newName = materialName + "_customDensity";

  G4Material* newMaterial = new G4Material(newName, density, baseMaterial);

  fTargetMaterial = newMaterial;

  if (G4StateManager::GetStateManager()->GetCurrentState() != G4State_PreInit) {
    G4RunManager::GetRunManager()->ReinitializeGeometry();
  }
}

void DetectorConstruction::SetSize(G4double value)
{
  if (value > 0.) {
    fTargetHalfSize = value;
  }

  // Мир держим больше мишени
  fWorldHalfSize = 10.0 * fTargetHalfSize;

  if (G4StateManager::GetStateManager()->GetCurrentState() != G4State_PreInit) {
    G4RunManager::GetRunManager()->ReinitializeGeometry();
  }
}