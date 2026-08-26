'# MWS Version: Version 2024.0 - Sep 01 2023 - ACIS 33.0.1 -

'# length = mm
'# frequency = GHz
'# time = ns
'# frequency range: fmin = 9.99e9*Units.GetFrequencySIToUnit fmax = 10.01e9*Units.GetFrequencySIToUnit
'# created = '[VERSION]2024.0|33.0.1|20230901[/VERSION]


'@ atomic s25 setup

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
With STL
  .Reset
  .FileName "D:\cst_work\drone3d_sim_mesh_s25.stl"
  .Name "drone"
  .Component "default"
  .ScaleToUnit "True"
  .ImportFileUnits "m"
  .ImportToActiveCoordinateSystem "False"
  .Read
End With
Solid.ChangeMaterial "default:drone", "PEC"
Solver.FrequencyRange "9.99e9*Units.GetFrequencySIToUnit", "10.01e9*Units.GetFrequencySIToUnit"
With PlaneWave
  .Reset
  .Normal "1", "0", "0"
  .EVector "0", "0", "1"
  .Polarization "Linear"
  .ReferenceFrequency "10e9*Units.GetFrequencySIToUnit"
  .PhaseDifference "-90"
  .CircularDirection "Left"
End With
With FDSolver
  .Reset
  .SetMethod "Surface", "General purpose"
  .UseFastRCSSweepIntEq "True"
  .SetMRCSSweepProperties "0", "350", "35", "90", "90", "1", "1", "0"
End With
With IESolver
  .Reset
  .ModeTrackingCMA "False"
End With

'@ IE RCS plane wave v6

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
With FDSolver
  .Reset
  .SetMethod "Surface", "General purpose"
  .Type "Iterative"
  .ResetExcitationList
  .AddToExcitationList "Plane Wave", "1"
  .UseFastRCSSweepIntEq "True"
  .SetMRCSSweepProperties "0", "350", "35", "90", "90", "1", "1", "0"
End With
With IESolver
  .Reset
  .ModeTrackingCMA "False"
End With

'@ IE RCS plane wave v7

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
With PlaneWave
  .Reset
  .Normal "1", "0", "0"
  .EVector "0", "0", "1"
  .Polarization "Linear"
  .ReferenceFrequency "10e9*Units.GetFrequencySIToUnit"
  .PhaseDifference "-90"
  .CircularDirection "Left"
  .Store
End With
With FDSolver
  .Reset
  .SetMethod "Surface", "General purpose"
  .Type "Iterative"
  .ResetExcitationList
  .AddToExcitationList "Plane Wave", "1"
  .UseFastRCSSweepIntEq "True"
  .SetMRCSSweepProperties "0", "350", "35", "90", "90", "1", "1", "0"
End With
With IESolver
  .Reset
  .ModeTrackingCMA "False"
End With

'@ farfield monitor v2

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
With Monitor
  .Reset
  .Dimension "Volume"
  .Name "farfield (f=10.01)"
  .Domain "Frequency"
  .FieldType "Farfield"
  .Frequency "10.01"
  .Create
End With

'@ ff polar rcs theta90

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
With FarfieldPlot
  .Reset
  .Plottype "polar"
  .SetPlotMode "rcs"
  .Vary "phi"
  .Theta 90
  .Step 10
  .SetFrequency 10.01
  .SetScaleLinear "False"
  .DBUnit "0"
  .SetLogRange "40"
  .Plot
End With

'@ set pba mesh type

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
Mesh.MeshType "PBA"

'@ change solver type

'[VERSION]2024.0|33.0.1|20230901[/VERSION]
ChangeSolverType "HF Time Domain"

