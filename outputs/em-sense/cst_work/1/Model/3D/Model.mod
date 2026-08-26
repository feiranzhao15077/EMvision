'# MWS Version: Version 2024.0 - Sep 01 2023 - ACIS 33.0.1 -

'# length = mm
'# frequency = GHz
'# time = ns
'# frequency range: fmin = 9.99e9*Units.GetFrequencySIToUnit fmax = 10.01e9*Units.GetFrequencySIToUnit
'# created = '[VERSION]2024.0|33.0.1|20230901[/VERSION]


'@ STL import

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
With STL
  .Reset
  .FileName "D:\cst_work\drone3d_sim_mesh.stl"
  .Name "drone"
  .Component "default"
  .ScaleToUnit "True"
  .ImportFileUnits "m"
  .ImportToActiveCoordinateSystem "False"
  .Read
End With

'@ PEC material

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
Solid.ChangeMaterial "default:drone", "PEC"

'@ frequency

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
Solver.FrequencyRange "9.9e9*Units.GetFrequencySIToUnit", "10.1e9*Units.GetFrequencySIToUnit"

'@ plane wave excitation

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
With PlaneWave
  .Reset
  .Normal "1", "0", "0"
  .EVector "0", "0", "1"
  .Polarization "Linear"
  .ReferenceFrequency "10e9*Units.GetFrequencySIToUnit"
  .PhaseDifference "-90"
  .CircularDirection "Left"
End With

'@ IE sweep A

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
With FDSolver
  .Reset
  .SetMethod "Surface", "General purpose"
  .UseFastRCSSweepIntEq "True"
End With

'@ IE sweep B

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
With FDSolver
  .Reset
  .SetMethod "Surface", "General purpose"
  .UseFastRCSSweepIntEq "True"
  .SetMRCSSweepProperties "0", "350", "35", "90", "90", "1", "1", "0"
End With

'@ frequency tight

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
Solver.FrequencyRange "9.99e9*Units.GetFrequencySIToUnit", "10.01e9*Units.GetFrequencySIToUnit"

'@ freq samples

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
FDSolver.FrequencySamples "1"

'@ IE RCS sweep clean

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
With FDSolver
  .Reset
  .SetMethod "Surface", "General purpose"
  .UseFastRCSSweepIntEq "True"
  .SetMRCSSweepProperties "0", "350", "35", "90", "90", "1", "1", "0"
End With

