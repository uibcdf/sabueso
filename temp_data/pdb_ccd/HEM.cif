data_HEM
# 
_chem_comp.id                                    HEM 
_chem_comp.name                                  "PROTOPORPHYRIN IX CONTAINING FE" 
_chem_comp.type                                  NON-POLYMER 
_chem_comp.pdbx_type                             HETAIN 
_chem_comp.pdbx_comp_type                        "metal-containing ligand" 
_chem_comp.formula                               "C34 H32 Fe N4 O4" 
_chem_comp.mon_nstd_parent_comp_id               ? 
_chem_comp.pdbx_synonyms                         HEME 
_chem_comp.pdbx_formal_charge                    ? 
_chem_comp.pdbx_initial_date                     1999-07-08 
_chem_comp.pdbx_modified_date                    2026-11-20 
_chem_comp.pdbx_ambiguous_flag                   Y 
_chem_comp.pdbx_release_status                   REL 
_chem_comp.pdbx_replaced_by                      ? 
_chem_comp.pdbx_replaces                         MHM 
_chem_comp.formula_weight                        616.487 
_chem_comp.one_letter_code                       ? 
_chem_comp.three_letter_code                     HEM 
_chem_comp.pdbx_model_coordinates_details        ? 
_chem_comp.pdbx_model_coordinates_missing_flag   N 
_chem_comp.pdbx_ideal_coordinates_details        MetalCoord 
_chem_comp.pdbx_ideal_coordinates_missing_flag   N 
_chem_comp.pdbx_model_coordinates_db_code        3IA3 
_chem_comp.pdbx_subcomponent_list                ? 
_chem_comp.pdbx_processing_site                  RCSB 
_chem_comp.pdbx_pcm                              Y 
# 
loop_
_chem_comp_atom.comp_id 
_chem_comp_atom.atom_id 
_chem_comp_atom.alt_atom_id 
_chem_comp_atom.type_symbol 
_chem_comp_atom.charge 
_chem_comp_atom.pdbx_align 
_chem_comp_atom.pdbx_aromatic_flag 
_chem_comp_atom.pdbx_leaving_atom_flag 
_chem_comp_atom.pdbx_stereo_config 
_chem_comp_atom.pdbx_n_terminal_atom_flag 
_chem_comp_atom.pdbx_backbone_atom_flag 
_chem_comp_atom.pdbx_c_terminal_atom_flag 
_chem_comp_atom.model_Cartn_x 
_chem_comp_atom.model_Cartn_y 
_chem_comp_atom.model_Cartn_z 
_chem_comp_atom.pdbx_model_Cartn_x_ideal 
_chem_comp_atom.pdbx_model_Cartn_y_ideal 
_chem_comp_atom.pdbx_model_Cartn_z_ideal 
_chem_comp_atom.pdbx_component_atom_id 
_chem_comp_atom.pdbx_component_comp_id 
_chem_comp_atom.pdbx_ordinal 
HEM CHA  CHA  C  0  1 N N N N N N 2.748  -19.531 39.896 -2.247 0.162  0.792  CHA  HEM 1  
HEM CHB  CHB  C  0  1 N N N N N N 3.258  -17.744 35.477 0.851  3.415  -0.812 CHB  HEM 2  
HEM CHC  CHC  C  0  1 N N N N N N 1.703  -21.900 33.637 4.403  0.302  -0.091 CHC  HEM 3  
HEM CHD  CHD  C  0  1 N N N N N N 1.149  -23.677 38.059 1.125  -3.164 0.212  CHD  HEM 4  
HEM C1A  C1A  C  0  1 Y N N N N N 3.031  -18.673 38.872 -1.736 1.363  0.340  C1A  HEM 5  
HEM C2A  C2A  C  0  1 Y N N N N N 3.578  -17.325 39.013 -2.434 2.546  0.199  C2A  HEM 6  
HEM C3A  C3A  C  0  1 Y N N N N N 3.705  -16.820 37.785 -1.555 3.462  -0.280 C3A  HEM 7  
HEM C4A  C4A  C  0  1 Y N N N N N 3.256  -17.863 36.862 -0.331 2.849  -0.375 C4A  HEM 8  
HEM CMA  CMA  C  0  1 N N N N N N 4.227  -15.469 37.393 -1.896 4.899  -0.585 CMA  HEM 9  
HEM CAA  CAA  C  0  1 N N N N N N 3.945  -16.670 40.296 -3.904 2.767  0.456  CAA  HEM 10 
HEM CBA  CBA  C  0  1 N N N N N N 5.391  -17.138 40.581 -4.804 2.419  -0.726 CBA  HEM 11 
HEM CGA  CGA  C  0  1 N N N N N N 6.095  -16.663 41.825 -6.270 2.567  -0.428 CGA  HEM 12 
HEM O1A  O1A  O  0  1 N N N N N N 7.098  -15.928 41.683 -6.913 3.577  -0.669 O1A  HEM 13 
HEM O2A  O2A  O  0  1 N N N N N N 5.657  -17.040 42.940 -6.790 1.492  0.121  O2A  HEM 14 
HEM C1B  C1B  C  0  1 N N N N N N 2.888  -18.698 34.579 2.127  2.897  -0.695 C1B  HEM 15 
HEM C2B  C2B  C  0  1 N N N N N N 2.933  -18.535 33.146 3.308  3.595  -0.922 C2B  HEM 16 
HEM C3B  C3B  C  0  1 N N N N N N 2.499  -19.716 32.632 4.379  2.728  -0.672 C3B  HEM 17 
HEM C4B  C4B  C  0  1 N N N N N N 2.187  -20.580 33.743 3.770  1.507  -0.385 C4B  HEM 18 
HEM CMB  CMB  C  0  1 N N N N N N 3.391  -17.290 32.422 3.441  5.054  -1.275 CMB  HEM 19 
HEM CAB  CAB  C  0  1 N N N N N N 2.345  -20.140 31.217 5.811  3.110  -0.840 CAB  HEM 20 
HEM CBB  CBB  C  0  1 N N N N N N 1.755  -19.492 30.233 6.939  2.592  -0.412 CBB  HEM 21 
HEM C1C  C1C  C  0  1 N N N N N N 1.395  -22.786 34.659 3.842  -0.960 0.003  C1C  HEM 22 
HEM C2C  C2C  C  0  1 N N N N N N 0.854  -24.130 34.500 4.544  -2.161 0.073  C2C  HEM 23 
HEM C3C  C3C  C  0  1 N N N N N N 0.689  -24.626 35.757 3.611  -3.202 0.176  C3C  HEM 24 
HEM C4C  C4C  C  0  1 N N N N N N 1.139  -23.583 36.674 2.375  -2.557 0.162  C4C  HEM 25 
HEM CMC  CMC  C  0  1 N N N N N N 0.550  -24.782 33.175 6.040  -2.335 0.050  CMC  HEM 26 
HEM CAC  CAC  C  0  1 N N N N N N 0.164  -25.943 36.196 3.965  -4.650 0.247  CAC  HEM 27 
HEM CBC  CBC  C  0  1 N N N N N N 0.498  -27.158 35.750 3.301  -5.720 0.624  CBC  HEM 28 
HEM C1D  C1D  C  0  1 N N N N N N 1.550  -22.718 38.980 -0.101 -2.585 0.471  C1D  HEM 29 
HEM C2D  C2D  C  0  1 N N N N N N 1.513  -22.879 40.415 -1.273 -3.239 0.763  C2D  HEM 30 
HEM C3D  C3D  C  0  1 N N N N N N 1.951  -21.691 40.929 -2.230 -2.296 0.949  C3D  HEM 31 
HEM C4D  C4D  C  0  1 N N N N N N 2.277  -20.826 39.811 -1.633 -1.073 0.718  C4D  HEM 32 
HEM CMD  CMD  C  0  1 N N N N N N 1.055  -24.094 41.156 -1.489 -4.725 0.906  CMD  HEM 33 
HEM CAD  CAD  C  0  1 N N N N N N 2.048  -21.326 42.352 -3.681 -2.548 1.277  CAD  HEM 34 
HEM CBD  CBD  C  0  1 N N N N N N 0.741  -20.498 42.530 -4.590 -2.651 0.056  CBD  HEM 35 
HEM CGD  CGD  C  0  1 N N N N N N 0.578  -19.987 43.892 -6.027 -2.930 0.398  CGD  HEM 36 
HEM O1D  O1D  O  0  1 N N N N N N 1.387  -19.103 44.303 -6.872 -2.060 0.536  O1D  HEM 37 
HEM O2D  O2D  O  0  1 N N N N N N -0.401 -20.468 44.537 -6.279 -4.213 0.535  O2D  HEM 38 
HEM NA   NA   N  -1 1 Y N N N N N 2.863  -18.969 37.554 -0.420 1.535  0.003  NA   HEM 39 
HEM NB   NB   N  0  1 N N N N N N 2.439  -19.944 34.911 2.376  1.594  -0.369 NB   HEM 40 
HEM NC   NC   N  -1 1 N N N N N N 1.537  -22.509 35.976 2.493  -1.169 0.061  NC   HEM 41 
HEM ND   ND   N  0  1 N N N N N N 2.008  -21.465 38.663 -0.302 -1.231 0.434  ND   HEM 42 
HEM FE   FE   FE ?  0 N N N N N N 2.196  -20.749 36.814 1.066  0.217  0.256  FE   HEM 43 
HEM HHB  HHB  H  0  1 N N N N N N 3.587  -16.798 35.072 0.773  4.216  -1.309 HHB  HEM 44 
HEM HHC  HHC  H  0  1 N N N N N N 1.553  -22.268 32.633 5.328  0.364  0.090  HHC  HEM 45 
HEM HHD  HHD  H  0  1 N N N N N N 0.802  -24.613 38.472 1.114  -4.072 -0.052 HHD  HEM 46 
HEM HMA  HMA  H  0  1 N N N N N N 4.199  -15.368 36.298 -1.093 5.407  -0.774 HMA  HEM 47 
HEM HMAA HMAA H  0  0 N N N N N N 3.601  -14.688 37.849 -2.343 5.298  0.179  HMAA HEM 48 
HEM HMAB HMAB H  0  0 N N N N N N 5.264  -15.360 37.745 -2.486 4.936  -1.356 HMAB HEM 49 
HEM HAA  HAA  H  0  1 N N N N N N 3.905  -15.575 40.197 -4.062 3.703  0.706  HAA  HEM 50 
HEM HAAA HAAA H  0  0 N N N N N N 3.268  -16.991 41.102 -4.183 2.231  1.230  HAAA HEM 51 
HEM HBA  HBA  H  0  1 N N N N N N 5.368  -18.237 40.627 -4.627 1.490  -1.002 HBA  HEM 52 
HEM HBAA HBAA H  0  0 N N N N N N 6.004  -16.819 39.725 -4.578 3.005  -1.485 HBAA HEM 53 
HEM HMB  HMB  H  0  1 N N N N N N 3.319  -17.449 31.336 4.244  5.421  -0.874 HMB  HEM 54 
HEM HMBA HMBA H  0  0 N N N N N N 2.753  -16.442 32.711 2.676  5.549  -0.943 HMBA HEM 55 
HEM HMBB HMBB H  0  0 N N N N N N 4.435  -17.072 32.692 3.491  5.151  -2.240 HMBB HEM 56 
HEM HAB  HAB  H  0  1 N N N N N N 2.770  -21.100 30.963 5.966  3.857  -1.396 HAB  HEM 57 
HEM HBB  HBB  H  0  1 N N N N N N 1.719  -19.927 29.245 7.760  2.968  -0.685 HBB  HEM 58 
HEM HBBA HBBA H  0  0 N N N N N N 1.308  -18.526 30.414 6.932  1.875  0.198  HBBA HEM 59 
HEM HMC  HMC  H  0  1 N N N N N N 0.153  -25.793 33.346 6.290  -3.142 0.527  HMC  HEM 60 
HEM HMCA HMCA H  0  0 N N N N N N -0.196 -24.182 32.634 6.471  -1.580 0.481  HMCA HEM 61 
HEM HMCB HMCB H  0  0 N N N N N N 1.472  -24.846 32.578 6.346  -2.397 -0.869 HMCB HEM 62 
HEM HAC  HAC  H  0  1 N N N N N N -0.583 -25.916 36.975 4.825  -4.873 -0.073 HAC  HEM 63 
HEM HBC  HBC  H  0  1 N N N N N N 0.027  -28.035 36.169 3.701  -6.570 0.546  HBC  HEM 64 
HEM HBCA HBCA H  0  0 N N N N N N 1.239  -27.263 34.971 2.443  -5.638 1.004  HBCA HEM 65 
HEM HMD  HMD  H  0  1 N N N N N N 1.142  -23.919 42.238 -1.935 -4.912 1.748  HMD  HEM 66 
HEM HMDA HMDA H  0  0 N N N N N N 0.006  -24.304 40.902 -0.642 -5.195 0.892  HMDA HEM 67 
HEM HMDB HMDB H  0  0 N N N N N N 1.680  -24.954 40.872 -2.042 -5.043 0.174  HMDB HEM 68 
HEM HAD  HAD  H  0  1 N N N N N N 2.055  -22.216 42.999 -4.014 -1.827 1.855  HAD  HEM 69 
HEM HADA HADA H  0  0 N N N N N N 2.943  -20.719 42.554 -3.766 -3.373 1.802  HADA HEM 70 
HEM HBD  HBD  H  0  1 N N N N N N 0.767  -19.646 41.835 -4.257 -3.367 -0.533 HBD  HEM 71 
HEM HBDA HBDA H  0  0 N N N N N N -0.119 -21.141 42.290 -4.546 -1.805 -0.448 HBDA HEM 72 
HEM H2A  H2A  H  0  1 N N N N N N 6.201  -16.682 43.632 -7.646 1.589  0.291  H2A  HEM 73 
HEM H2D  H2D  H  0  1 N N N N N N -0.445 -20.063 45.395 -7.120 -4.365 0.735  H2D  HEM 74 
HEM HHA  HHA  H  0  1 N N N N N N 2.913  -19.150 40.893 -3.082 0.196  1.235  HHA  HEM 75 
# 
loop_
_chem_comp_bond.comp_id 
_chem_comp_bond.atom_id_1 
_chem_comp_bond.atom_id_2 
_chem_comp_bond.value_order 
_chem_comp_bond.pdbx_aromatic_flag 
_chem_comp_bond.pdbx_stereo_config 
_chem_comp_bond.pdbx_metal_coordination_flag 
_chem_comp_bond.pdbx_metal_pi_flag 
_chem_comp_bond.pdbx_ordinal 
HEM CHA C1A  SING N N N N 1  
HEM CHA C4D  DOUB N N N N 2  
HEM CHA HHA  SING N N N N 3  
HEM CHB C4A  SING N N N N 4  
HEM CHB C1B  DOUB N N N N 5  
HEM CHB HHB  SING N N N N 6  
HEM CHC C4B  SING N N N N 7  
HEM CHC C1C  DOUB N N N N 8  
HEM CHC HHC  SING N N N N 9  
HEM CHD C4C  DOUB N N N N 10 
HEM CHD C1D  SING N N N N 11 
HEM CHD HHD  SING N N N N 12 
HEM C1A C2A  DOUB Y N N N 13 
HEM C1A NA   SING Y N N N 14 
HEM C2A C3A  SING Y N N N 15 
HEM C2A CAA  SING N N N N 16 
HEM C3A C4A  DOUB Y N N N 17 
HEM C3A CMA  SING N N N N 18 
HEM C4A NA   SING Y N N N 19 
HEM CMA HMA  SING N N N N 20 
HEM CMA HMAA SING N N N N 21 
HEM CMA HMAB SING N N N N 22 
HEM CAA CBA  SING N N N N 23 
HEM CAA HAA  SING N N N N 24 
HEM CAA HAAA SING N N N N 25 
HEM CBA CGA  SING N N N N 26 
HEM CBA HBA  SING N N N N 27 
HEM CBA HBAA SING N N N N 28 
HEM CGA O1A  DOUB N N N N 29 
HEM CGA O2A  SING N N N N 30 
HEM C1B C2B  SING N N N N 31 
HEM C1B NB   SING N N N N 32 
HEM C2B C3B  DOUB N N N N 33 
HEM C2B CMB  SING N N N N 34 
HEM C3B C4B  SING N N N N 35 
HEM C3B CAB  SING N N N N 36 
HEM C4B NB   DOUB N N N N 37 
HEM CMB HMB  SING N N N N 38 
HEM CMB HMBA SING N N N N 39 
HEM CMB HMBB SING N N N N 40 
HEM CAB CBB  DOUB N N N N 41 
HEM CAB HAB  SING N N N N 42 
HEM CBB HBB  SING N N N N 43 
HEM CBB HBBA SING N N N N 44 
HEM C1C C2C  SING N N N N 45 
HEM C1C NC   SING N N N N 46 
HEM C2C C3C  DOUB N N N N 47 
HEM C2C CMC  SING N N N N 48 
HEM C3C C4C  SING N N N N 49 
HEM C3C CAC  SING N N N N 50 
HEM C4C NC   SING N N N N 51 
HEM CMC HMC  SING N N N N 52 
HEM CMC HMCA SING N N N N 53 
HEM CMC HMCB SING N N N N 54 
HEM CAC CBC  DOUB N N N N 55 
HEM CAC HAC  SING N N N N 56 
HEM CBC HBC  SING N N N N 57 
HEM CBC HBCA SING N N N N 58 
HEM C1D C2D  SING N N N N 59 
HEM C1D ND   DOUB N N N N 60 
HEM C2D C3D  DOUB N N N N 61 
HEM C2D CMD  SING N N N N 62 
HEM C3D C4D  SING N N N N 63 
HEM C3D CAD  SING N N N N 64 
HEM C4D ND   SING N N N N 65 
HEM CMD HMD  SING N N N N 66 
HEM CMD HMDA SING N N N N 67 
HEM CMD HMDB SING N N N N 68 
HEM CAD CBD  SING N N N N 69 
HEM CAD HAD  SING N N N N 70 
HEM CAD HADA SING N N N N 71 
HEM CBD CGD  SING N N N N 72 
HEM CBD HBD  SING N N N N 73 
HEM CBD HBDA SING N N N N 74 
HEM CGD O1D  DOUB N N N N 75 
HEM CGD O2D  SING N N N N 76 
HEM O2A H2A  SING N N N N 77 
HEM O2D H2D  SING N N N N 78 
HEM FE  NA   SING N N Y N 79 
HEM FE  NB   SING N N Y N 80 
HEM FE  NC   SING N N Y N 81 
HEM FE  ND   SING N N Y N 82 
# 
loop_
_pdbx_chem_comp_descriptor.comp_id 
_pdbx_chem_comp_descriptor.type 
_pdbx_chem_comp_descriptor.program 
_pdbx_chem_comp_descriptor.program_version 
_pdbx_chem_comp_descriptor.descriptor 
HEM SMILES           ACDLabs              14.52   "O=C(O)CCC1=C2C=C3C(CCC(=O)O)=C(C)C=4C=C5[N-]6C(=CC=7C(C=C)=C(C)C8=CC([N-]2[Fe]6(N3=4)N=78)=C1C)C(C)=C5C=C"                                                                                                                                                                             
HEM InChI            InChI                1.06    "InChI=1S/C34H34N4O4.Fe/c1-7-21-17(3)25-13-26-19(5)23(9-11-33(39)40)31(37-26)16-32-24(10-12-34(41)42)20(6)28(38-32)15-30-22(8-2)18(4)27(36-30)14-29(21)35-25;/h7-8,13-16H,1-2,9-12H2,3-6H3,(H4,35,36,37,38,39,40,41,42);/p-2/b25-13-,26-13-,27-14-,28-15-,29-14-,30-15-,31-16-,32-16-;" 
HEM InChIKey         InChI                1.06    RNQMHXMGXVQRMV-RGGAHWMASA-L                                                                                                                                                                                                                                                             
HEM SMILES_CANONICAL CACTVS               3.385   "[Fe].Cc1c2[n-]c(C=C3N=C(C=C4[N-]C(=CC5=NC(=C2)C(=C5C=C)C)C(=C4C=C)C)C(=C3CCC(O)=O)C)c1CCC(O)=O"                                                                                                                                                                                        
HEM SMILES           CACTVS               3.385   "[Fe].Cc1c2[n-]c(C=C3N=C(C=C4[N-]C(=CC5=NC(=C2)C(=C5C=C)C)C(=C4C=C)C)C(=C3CCC(O)=O)C)c1CCC(O)=O"                                                                                                                                                                                        
HEM SMILES_CANONICAL "OpenEye OEToolkits" 3.1.0.0 "CC1=C(C2=CC3=[N]4C(=CC5=C(C(=C6[N-]5[Fe]47[N-]2C1=CC8=[N]7C(=C6)C(=C8C=C)C)C)CCC(=O)O)C(=C3C)CCC(=O)O)C=C"                                                                                                                                                                             
HEM SMILES           "OpenEye OEToolkits" 3.1.0.0 "CC1=C(C2=CC3=[N]4C(=CC5=C(C(=C6[N-]5[Fe]47[N-]2C1=CC8=[N]7C(=C6)C(=C8C=C)C)C)CCC(=O)O)C(=C3C)CCC(=O)O)C=C"                                                                                                                                                                             
# 
loop_
_pdbx_chem_comp_identifier.comp_id 
_pdbx_chem_comp_identifier.type 
_pdbx_chem_comp_identifier.program 
_pdbx_chem_comp_identifier.program_version 
_pdbx_chem_comp_identifier.identifier 
HEM "SYSTEMATIC NAME" "OpenEye OEToolkits" 1.6.1 "3-[(5Z,10Z,14Z,19Z)-18-(2-carboxyethyl)-8,13-bis(ethenyl)-3,7,12,17-tetramethyl-21,23-dihydroporphyrin-2-yl]propanoic acid"                        
HEM "SYSTEMATIC NAME" ACDLabs              14.52 "(SP-4-2)-[(21R,23R)-2,18-bis(2-carboxyethyl)-8,13-diethenyl-3,7,12,17-tetramethylporphine-21,23-diido-kappa~4~N~21~,N~22~,N~23~,N~24~]ferrate(2-)" 
# 
_pdbx_chem_comp_synonyms.ordinal      1 
_pdbx_chem_comp_synonyms.comp_id      HEM 
_pdbx_chem_comp_synonyms.name         HEME 
_pdbx_chem_comp_synonyms.provenance   ? 
_pdbx_chem_comp_synonyms.type         ? 
# 
loop_
_pdbx_chem_comp_atom_coordination.geometry_id 
_pdbx_chem_comp_atom_coordination.comp_id 
_pdbx_chem_comp_atom_coordination.atom_id 
_pdbx_chem_comp_atom_coordination.number 
_pdbx_chem_comp_atom_coordination.geometry_calculated 
_pdbx_chem_comp_atom_coordination.geometry_generic 
_pdbx_chem_comp_atom_coordination.geometry_abbr 
_pdbx_chem_comp_atom_coordination.provenance 
1 HEM FE 6 octahedron       octahedral         OCT FindGeo    
1 HEM FE 6 octahedral       octahedral         OCT MetalCoord 
2 HEM FE 5 "square pyramid" "square pyramidal" SPY FindGeo    
2 HEM FE 5 square-pyramid   "square pyramidal" SQP MetalCoord 
# 
loop_
_pdbx_chem_comp_atom_coordination_sphere.id 
_pdbx_chem_comp_atom_coordination_sphere.geometry_id 
_pdbx_chem_comp_atom_coordination_sphere.comp_id 
_pdbx_chem_comp_atom_coordination_sphere.atom_id 
_pdbx_chem_comp_atom_coordination_sphere.descriptor 
_pdbx_chem_comp_atom_coordination_sphere.provenance 
1  1 HEM FE "@OCT{Fe,N,N,N,N,N,N}"  MetalCoord 
2  1 HEM FE "@OCT{Fe,N,N,N,N,N,O}"  MetalCoord 
3  1 HEM FE "@OCT{Fe,N,N,N,N,O,O}"  MetalCoord 
4  1 HEM FE "@OCT{Fe,C,N,N,N,N,N}"  MetalCoord 
5  1 HEM FE "@OCT{Fe,N,N,N,N,O,S}"  MetalCoord 
6  1 HEM FE "@OCT{Fe,C,N,S,N,N,N}"  MetalCoord 
7  1 HEM FE "@OCT{Fe,N,N,N,N,N,S}"  MetalCoord 
8  1 HEM FE "@OCT{Fe,F,N,N,N,N,N}"  MetalCoord 
9  1 HEM FE "@OCT{Fe,N,N,N,N,S,S}"  MetalCoord 
10 1 HEM FE "@OCT{Fe,Cl,N,N,N,N,N}" MetalCoord 
11 1 HEM FE "@OCT{Fe,Cl,N,S,N,N,N}" MetalCoord 
12 1 HEM FE "@OCT{Fe,C,N,O,N,N,N}"  MetalCoord 
13 1 HEM FE "@OCT{Fe,N,N,N,N,O,Se}" MetalCoord 
14 1 HEM FE "@OCT{Fe,C,N,C,N,N,N}"  MetalCoord 
15 1 HEM FE "@OCT{Fe,I,N,N,N,N,N}"  MetalCoord 
16 1 HEM FE "@OCT{Fe,N,N,N,N,N,Se}" MetalCoord 
17 1 HEM FE "@OCT{Fe,Br,N,S,N,N,N}" MetalCoord 
18 1 HEM FE "@OCT{Fe,N,N,N,N,N,X}"  MetalCoord 
19 1 HEM FE "@OCT{Fe,Cl,N,O,N,N,N}" MetalCoord 
20 2 HEM FE "@SQP{Fe,N,N,N,N,N}"    MetalCoord 
21 2 HEM FE "@SQP{Fe,N,N,N,N,C}"    MetalCoord 
22 2 HEM FE "@SQP{Fe,N,N,N,N,S}"    MetalCoord 
23 2 HEM FE "@SQP{Fe,N,N,N,N,O}"    MetalCoord 
24 2 HEM FE "@SQP{Fe,N,N,N,N,Cl}"   MetalCoord 
25 2 HEM FE "@SQP{Fe,N,N,N,N,Se}"   MetalCoord 
# 
loop_
_pdbx_chem_comp_pcm.pcm_id 
_pdbx_chem_comp_pcm.comp_id 
_pdbx_chem_comp_pcm.modified_residue_id 
_pdbx_chem_comp_pcm.type 
_pdbx_chem_comp_pcm.category 
_pdbx_chem_comp_pcm.position 
_pdbx_chem_comp_pcm.polypeptide_position 
_pdbx_chem_comp_pcm.comp_id_linking_atom 
_pdbx_chem_comp_pcm.modified_residue_id_linking_atom 
_pdbx_chem_comp_pcm.uniprot_specific_ptm_accession 
_pdbx_chem_comp_pcm.uniprot_generic_ptm_accession 
1  HEM ASP None Heme/heme-like       "Amino-acid side chain" "Any position" CMD OD2 ? ? 
2  HEM CYS None Heme/heme-like       "Amino-acid side chain" "Any position" CAB SG  ? ? 
3  HEM CYS None Heme/heme-like       "Amino-acid side chain" "Any position" CAC SG  ? ? 
4  HEM GLU None Heme/heme-like       "Amino-acid side chain" "Any position" CMB OE2 ? ? 
5  HEM GLU None Heme/heme-like       "Amino-acid side chain" "Any position" CMD OE2 ? ? 
6  HEM HIS None Heme/heme-like       "Amino-acid side chain" "Any position" CAB NE2 ? ? 
7  HEM MET None Heme/heme-like       "Amino-acid side chain" "Any position" CBB SD  ? ? 
8  HEM ALA None "Metal coordination" "Amino-acid backbone"   "Any position" FE  O   ? ? 
9  HEM ARG None "Metal coordination" "Amino-acid side chain" "Any position" FE  NH1 ? ? 
10 HEM CYS None "Metal coordination" "Amino-acid side chain" "Any position" FE  SG  ? ? 
11 HEM DTR None "Metal coordination" "Amino-acid backbone"   "Any position" FE  O   ? ? 
12 HEM GLN None "Metal coordination" "Amino-acid side chain" "Any position" FE  NE2 ? ? 
13 HEM GLU None "Metal coordination" "Amino-acid side chain" "Any position" FE  OE1 ? ? 
14 HEM GLU None "Metal coordination" "Amino-acid side chain" "Any position" FE  OE2 ? ? 
15 HEM GLY None "Metal coordination" "Amino-acid backbone"   "Any position" FE  N   ? ? 
16 HEM HIS None "Metal coordination" "Amino-acid side chain" "Any position" FE  NE2 ? ? 
17 HEM HIS None "Metal coordination" "Amino-acid side chain" "Any position" FE  ND1 ? ? 
18 HEM LYS None "Metal coordination" "Amino-acid side chain" "Any position" FE  NZ  ? ? 
19 HEM MET None "Metal coordination" "Amino-acid side chain" "Any position" FE  SD  ? ? 
20 HEM MET None "Metal coordination" "Amino-acid backbone"   "Any position" FE  N   ? ? 
21 HEM MHS None "Metal coordination" "Amino-acid side chain" "Any position" FE  NE2 ? ? 
22 HEM MSE None "Metal coordination" "Amino-acid side chain" "Any position" FE  SE  ? ? 
23 HEM PPI None "Metal coordination" "Amino-acid side chain" "Any position" FE  O1  ? ? 
24 HEM PRO None "Metal coordination" "Amino-acid backbone"   "Any position" FE  N   ? ? 
25 HEM SEC None "Metal coordination" "Amino-acid side chain" "Any position" FE  SE  ? ? 
26 HEM SER None "Metal coordination" "Amino-acid side chain" "Any position" FE  OG  ? ? 
27 HEM TRP None "Metal coordination" "Amino-acid side chain" "Any position" FE  NE1 ? ? 
28 HEM TRP None "Metal coordination" "Amino-acid backbone"   "Any position" FE  N   ? ? 
29 HEM TYR None "Metal coordination" "Amino-acid side chain" "Any position" FE  OH  ? ? 
30 HEM TYR None "Metal coordination" "Amino-acid backbone"   "Any position" FE  N   ? ? 
# 
loop_
_pdbx_chem_comp_audit.comp_id 
_pdbx_chem_comp_audit.action_type 
_pdbx_chem_comp_audit.date 
_pdbx_chem_comp_audit.processing_site 
HEM "Create component"   1999-07-08 RCSB 
HEM "Other modification" 2016-01-20 RCSB 
HEM "Modify synonyms"    2020-06-05 PDBE 
HEM "Modify PCM"         2024-09-27 PDBE 
HEM "Other modification" 2026-07-17 RCSB 
HEM "Other modification" 2026-07-31 RCSB 
HEM "Other modification" 2026-09-16 RCSB 
HEM "Modify charge"      2026-11-20 RCSB 
# 
