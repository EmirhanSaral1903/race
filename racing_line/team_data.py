"""Takim-sezon arac profilleri (scripts/calibrate_teams.py uretir; elle duzenlemeyin).

Her kayit: sezon, takim, renk, suruculer, kalibre parametreler, hiz hatasi ve
kalibrasyonda kullanilan kuru siralama turlari (gercek sure, model hatasi).
"""

TEAM_CARS: list[dict] = [
 {
  "year": 2023,
  "team": "Alfa Romeo",
  "lineage": "Sauber",
  "color": "#C92D4B",
  "drivers": [
   "Valtteri BOTTAS",
   "ZHOU Guanyu"
  ],
  "params": {
   "mu": 2.1361,
   "cl_a": 2.71,
   "cd_a": 1.2184,
   "power": 539000.0,
   "drs_factor": 0.8123,
   "traction": 0.3951
  },
  "rmse_kmh": 12.47,
  "laps": {
   "Monza": {
    "real": 81.94,
    "driver": "Valtteri BOTTAS",
    "model_error": -0.684
   },
   "Suzuka": {
    "real": 91.049,
    "driver": "Valtteri BOTTAS",
    "model_error": -1.547
   },
   "Budapest": {
    "real": 76.971,
    "driver": "ZHOU Guanyu",
    "model_error": 2.262
   },
   "Austin": {
    "real": 95.698,
    "driver": "ZHOU Guanyu",
    "model_error": -0.171
   },
   "Sakhir": {
    "real": 91.443,
    "driver": "Valtteri BOTTAS",
    "model_error": -2.335
   }
  }
 },
 {
  "year": 2023,
  "team": "AlphaTauri",
  "lineage": "Racing Bulls",
  "color": "#5E8FAA",
  "drivers": [
   "Daniel RICCIARDO",
   "Yuki TSUNODA"
  ],
  "params": {
   "mu": 2.14,
   "cl_a": 2.8476,
   "cd_a": 1.3478,
   "power": 561900.0,
   "drs_factor": 0.807,
   "traction": 0.3777
  },
  "rmse_kmh": 11.85,
  "laps": {
   "Monza": {
    "real": 81.594,
    "driver": "Yuki TSUNODA",
    "model_error": -0.307
   },
   "Suzuka": {
    "real": 90.204,
    "driver": "Yuki TSUNODA",
    "model_error": -0.926
   },
   "Budapest": {
    "real": 78.002,
    "driver": "Daniel RICCIARDO",
    "model_error": 0.941
   },
   "Austin": {
    "real": 95.697,
    "driver": "Yuki TSUNODA",
    "model_error": -0.262
   },
   "Sakhir": {
    "real": 91.4,
    "driver": "Yuki TSUNODA",
    "model_error": -2.367
   }
  }
 },
 {
  "year": 2023,
  "team": "Alpine",
  "lineage": "Alpine",
  "color": "#2293D1",
  "drivers": [
   "Esteban OCON",
   "Pierre GASLY"
  ],
  "params": {
   "mu": 2.0837,
   "cl_a": 2.9607,
   "cd_a": 1.3771,
   "power": 568500.0,
   "drs_factor": 0.7864,
   "traction": 0.3948
  },
  "rmse_kmh": 11.58,
  "laps": {
   "Monza": {
    "real": 82.545,
    "driver": "Pierre GASLY",
    "model_error": -1.088
   },
   "Suzuka": {
    "real": 90.509,
    "driver": "Pierre GASLY",
    "model_error": -0.967
   },
   "Budapest": {
    "real": 77.841,
    "driver": "Esteban OCON",
    "model_error": 1.442
   },
   "Austin": {
    "real": 95.089,
    "driver": "Pierre GASLY",
    "model_error": 0.56
   },
   "Sakhir": {
    "real": 90.914,
    "driver": "Esteban OCON",
    "model_error": -1.678
   }
  }
 },
 {
  "year": 2023,
  "team": "Aston Martin",
  "lineage": "Aston Martin",
  "color": "#358C75",
  "drivers": [
   "Fernando ALONSO"
  ],
  "params": {
   "mu": 2.2173,
   "cl_a": 2.6082,
   "cd_a": 1.2621,
   "power": 535500.0,
   "drs_factor": 0.7885,
   "traction": 0.3911
  },
  "rmse_kmh": 13.3,
  "laps": {
   "Monza": {
    "real": 81.417,
    "driver": "Fernando ALONSO",
    "model_error": -0.445
   },
   "Suzuka": {
    "real": 90.465,
    "driver": "Fernando ALONSO",
    "model_error": -1.626
   },
   "Budapest": {
    "real": 77.035,
    "driver": "Fernando ALONSO",
    "model_error": 1.282
   },
   "Sakhir": {
    "real": 90.336,
    "driver": "Fernando ALONSO",
    "model_error": -1.948
   }
  }
 },
 {
  "year": 2023,
  "team": "Ferrari",
  "lineage": "Ferrari",
  "color": "#F91536",
  "drivers": [
   "Carlos SAINZ",
   "Charles LECLERC"
  ],
  "params": {
   "mu": 2.0507,
   "cl_a": 3.2512,
   "cd_a": 1.3042,
   "power": 548800.0,
   "drs_factor": 0.7605,
   "traction": 0.4266
  },
  "rmse_kmh": 11.44,
  "laps": {
   "Monza": {
    "real": 80.294,
    "driver": "Carlos SAINZ",
    "model_error": 0.172
   },
   "Suzuka": {
    "real": 89.542,
    "driver": "Charles LECLERC",
    "model_error": -1.214
   },
   "Budapest": {
    "real": 76.992,
    "driver": "Charles LECLERC",
    "model_error": 1.239
   },
   "Austin": {
    "real": 94.723,
    "driver": "Charles LECLERC",
    "model_error": -0.471
   },
   "Sakhir": {
    "real": 90.0,
    "driver": "Charles LECLERC",
    "model_error": -1.752
   }
  }
 },
 {
  "year": 2023,
  "team": "Haas F1 Team",
  "lineage": "Haas F1 Team",
  "color": "#B6BABD",
  "drivers": [
   "Kevin MAGNUSSEN",
   "Nico HULKENBERG"
  ],
  "params": {
   "mu": 2.1531,
   "cl_a": 2.788,
   "cd_a": 1.3891,
   "power": 578000.0,
   "drs_factor": 0.7963,
   "traction": 0.3819
  },
  "rmse_kmh": 12.75,
  "laps": {
   "Monza": {
    "real": 81.776,
    "driver": "Nico HULKENBERG",
    "model_error": -0.586
   },
   "Suzuka": {
    "real": 90.665,
    "driver": "Kevin MAGNUSSEN",
    "model_error": -1.475
   },
   "Budapest": {
    "real": 77.186,
    "driver": "Nico HULKENBERG",
    "model_error": 1.657
   },
   "Austin": {
    "real": 95.88,
    "driver": "Kevin MAGNUSSEN",
    "model_error": -0.619
   },
   "Sakhir": {
    "real": 90.809,
    "driver": "Nico HULKENBERG",
    "model_error": -1.977
   }
  }
 },
 {
  "year": 2023,
  "team": "McLaren",
  "lineage": "McLaren",
  "color": "#F58020",
  "drivers": [
   "Lando NORRIS",
   "Oscar PIASTRI"
  ],
  "params": {
   "mu": 2.0277,
   "cl_a": 3.3599,
   "cd_a": 1.2702,
   "power": 535200.0,
   "drs_factor": 0.7907,
   "traction": 0.4035
  },
  "rmse_kmh": 11.96,
  "laps": {
   "Monza": {
    "real": 80.785,
    "driver": "Oscar PIASTRI",
    "model_error": -0.008
   },
   "Suzuka": {
    "real": 89.458,
    "driver": "Oscar PIASTRI",
    "model_error": -0.742
   },
   "Budapest": {
    "real": 76.694,
    "driver": "Lando NORRIS",
    "model_error": 1.956
   },
   "Austin": {
    "real": 94.853,
    "driver": "Lando NORRIS",
    "model_error": 0.093
   },
   "Sakhir": {
    "real": 91.381,
    "driver": "Lando NORRIS",
    "model_error": -2.53
   }
  }
 },
 {
  "year": 2023,
  "team": "Mercedes",
  "lineage": "Mercedes",
  "color": "#6CD3BF",
  "drivers": [
   "George RUSSELL",
   "Lewis HAMILTON"
  ],
  "params": {
   "mu": 2.2258,
   "cl_a": 2.7286,
   "cd_a": 1.4501,
   "power": 593100.0,
   "drs_factor": 0.8214,
   "traction": 0.3766
  },
  "rmse_kmh": 11.77,
  "laps": {
   "Monza": {
    "real": 80.671,
    "driver": "George RUSSELL",
    "model_error": -0.008
   },
   "Suzuka": {
    "real": 89.908,
    "driver": "Lewis HAMILTON",
    "model_error": -1.576
   },
   "Budapest": {
    "real": 76.609,
    "driver": "Lewis HAMILTON",
    "model_error": 1.236
   },
   "Austin": {
    "real": 94.862,
    "driver": "Lewis HAMILTON",
    "model_error": -0.623
   },
   "Sakhir": {
    "real": 90.34,
    "driver": "George RUSSELL",
    "model_error": -2.359
   }
  }
 },
 {
  "year": 2023,
  "team": "Red Bull Racing",
  "lineage": "Red Bull Racing",
  "color": "#3671C6",
  "drivers": [
   "Max VERSTAPPEN"
  ],
  "params": {
   "mu": 2.1252,
   "cl_a": 3.1922,
   "cd_a": 1.2691,
   "power": 533800.0,
   "drs_factor": 0.7593,
   "traction": 0.3675
  },
  "rmse_kmh": 12.38,
  "laps": {
   "Monza": {
    "real": 80.307,
    "driver": "Max VERSTAPPEN",
    "model_error": -0.078
   },
   "Suzuka": {
    "real": 88.877,
    "driver": "Max VERSTAPPEN",
    "model_error": -0.804
   },
   "Budapest": {
    "real": 76.612,
    "driver": "Max VERSTAPPEN",
    "model_error": 1.236
   },
   "Austin": {
    "real": 94.718,
    "driver": "Max VERSTAPPEN",
    "model_error": -0.377
   },
   "Sakhir": {
    "real": 89.708,
    "driver": "Max VERSTAPPEN",
    "model_error": -1.49
   }
  }
 },
 {
  "year": 2023,
  "team": "Williams",
  "lineage": "Williams",
  "color": "#37BEDD",
  "drivers": [
   "Alexander ALBON"
  ],
  "params": {
   "mu": 1.9986,
   "cl_a": 3.1772,
   "cd_a": 1.1889,
   "power": 562300.0,
   "drs_factor": 0.8697,
   "traction": 0.3895
  },
  "rmse_kmh": 11.6,
  "laps": {
   "Monza": {
    "real": 80.76,
    "driver": "Alexander ALBON",
    "model_error": 0.134
   },
   "Budapest": {
    "real": 78.917,
    "driver": "Alexander ALBON",
    "model_error": 1.005
   },
   "Austin": {
    "real": 96.315,
    "driver": "Alexander ALBON",
    "model_error": -0.089
   },
   "Sakhir": {
    "real": 91.461,
    "driver": "Alexander ALBON",
    "model_error": -1.878
   }
  }
 },
 {
  "year": 2024,
  "team": "Alpine",
  "lineage": "Alpine",
  "color": "#0093cc",
  "drivers": [
   "Esteban OCON",
   "Pierre GASLY"
  ],
  "params": {
   "mu": 2.0601,
   "cl_a": 3.2375,
   "cd_a": 1.2506,
   "power": 532900.0,
   "drs_factor": 0.7773,
   "traction": 0.4139
  },
  "rmse_kmh": 12.19,
  "laps": {
   "Monza": {
    "real": 80.738,
    "driver": "Pierre GASLY",
    "model_error": -0.222
   },
   "Suzuka": {
    "real": 89.811,
    "driver": "Esteban OCON",
    "model_error": -1.392
   },
   "Austin": {
    "real": 93.018,
    "driver": "Pierre GASLY",
    "model_error": 1.511
   },
   "Zandvoort": {
    "real": 70.815,
    "driver": "Pierre GASLY",
    "model_error": 2.829
   },
   "Sakhir": {
    "real": 90.793,
    "driver": "Esteban OCON",
    "model_error": -2.373
   }
  }
 },
 {
  "year": 2024,
  "team": "Aston Martin",
  "lineage": "Aston Martin",
  "color": "#229971",
  "drivers": [
   "Fernando ALONSO"
  ],
  "params": {
   "mu": 2.3357,
   "cl_a": 2.4939,
   "cd_a": 1.4567,
   "power": 589700.0,
   "drs_factor": 0.7731,
   "traction": 0.3675
  },
  "rmse_kmh": 12.73,
  "laps": {
   "Monza": {
    "real": 80.421,
    "driver": "Fernando ALONSO",
    "model_error": -0.226
   },
   "Suzuka": {
    "real": 88.686,
    "driver": "Fernando ALONSO",
    "model_error": -0.865
   },
   "Austin": {
    "real": 93.309,
    "driver": "Fernando ALONSO",
    "model_error": 0.152
   },
   "Zandvoort": {
    "real": 70.633,
    "driver": "Fernando ALONSO",
    "model_error": 2.004
   },
   "Sakhir": {
    "real": 89.542,
    "driver": "Fernando ALONSO",
    "model_error": -2.311
   }
  }
 },
 {
  "year": 2024,
  "team": "Ferrari",
  "lineage": "Ferrari",
  "color": "#E80020",
  "drivers": [
   "Carlos SAINZ",
   "Charles LECLERC"
  ],
  "params": {
   "mu": 2.3379,
   "cl_a": 2.5829,
   "cd_a": 1.4061,
   "power": 590700.0,
   "drs_factor": 0.7924,
   "traction": 0.3587
  },
  "rmse_kmh": 12.6,
  "laps": {
   "Monza": {
    "real": 79.461,
    "driver": "Charles LECLERC",
    "model_error": 0.103
   },
   "Suzuka": {
    "real": 88.682,
    "driver": "Carlos SAINZ",
    "model_error": -1.539
   },
   "Austin": {
    "real": 92.652,
    "driver": "Carlos SAINZ",
    "model_error": 0.345
   },
   "Zandvoort": {
    "real": 70.582,
    "driver": "Charles LECLERC",
    "model_error": 1.6
   },
   "Sakhir": {
    "real": 89.165,
    "driver": "Charles LECLERC",
    "model_error": -2.35
   }
  }
 },
 {
  "year": 2024,
  "team": "Haas F1 Team",
  "lineage": "Haas F1 Team",
  "color": "#B6BABD",
  "drivers": [
   "Kevin MAGNUSSEN",
   "Nico HULKENBERG"
  ],
  "params": {
   "mu": 2.2212,
   "cl_a": 2.7136,
   "cd_a": 1.4049,
   "power": 598500.0,
   "drs_factor": 0.7994,
   "traction": 0.3771
  },
  "rmse_kmh": 12.12,
  "laps": {
   "Monza": {
    "real": 80.339,
    "driver": "Nico HULKENBERG",
    "model_error": -0.174
   },
   "Suzuka": {
    "real": 89.494,
    "driver": "Nico HULKENBERG",
    "model_error": -1.41
   },
   "Austin": {
    "real": 93.474,
    "driver": "Kevin MAGNUSSEN",
    "model_error": 0.637
   },
   "Zandvoort": {
    "real": 71.215,
    "driver": "Nico HULKENBERG",
    "model_error": 1.999
   },
   "Sakhir": {
    "real": 89.851,
    "driver": "Nico HULKENBERG",
    "model_error": -2.123
   }
  }
 },
 {
  "year": 2024,
  "team": "Kick Sauber",
  "lineage": "Sauber",
  "color": "#52e252",
  "drivers": [
   "Valtteri BOTTAS"
  ],
  "params": {
   "mu": 2.2188,
   "cl_a": 2.6482,
   "cd_a": 1.37,
   "power": 577500.0,
   "drs_factor": 0.7734,
   "traction": 0.3722
  },
  "rmse_kmh": 12.8,
  "laps": {
   "Monza": {
    "real": 81.101,
    "driver": "Valtteri BOTTAS",
    "model_error": -0.457
   },
   "Suzuka": {
    "real": 89.593,
    "driver": "Valtteri BOTTAS",
    "model_error": -0.873
   },
   "Austin": {
    "real": 94.152,
    "driver": "Valtteri BOTTAS",
    "model_error": 0.611
   },
   "Zandvoort": {
    "real": 72.168,
    "driver": "Valtteri BOTTAS",
    "model_error": 1.513
   },
   "Sakhir": {
    "real": 90.756,
    "driver": "Valtteri BOTTAS",
    "model_error": -2.478
   }
  }
 },
 {
  "year": 2024,
  "team": "McLaren",
  "lineage": "McLaren",
  "color": "#FF8000",
  "drivers": [
   "Lando NORRIS"
  ],
  "params": {
   "mu": 2.3762,
   "cl_a": 2.5488,
   "cd_a": 1.4927,
   "power": 606800.0,
   "drs_factor": 0.7985,
   "traction": 0.3531
  },
  "rmse_kmh": 12.85,
  "laps": {
   "Monza": {
    "real": 79.327,
    "driver": "Lando NORRIS",
    "model_error": 0.282
   },
   "Suzuka": {
    "real": 88.489,
    "driver": "Lando NORRIS",
    "model_error": -1.423
   },
   "Austin": {
    "real": 92.33,
    "driver": "Lando NORRIS",
    "model_error": 0.505
   },
   "Zandvoort": {
    "real": 69.673,
    "driver": "Lando NORRIS",
    "model_error": 2.298
   },
   "Sakhir": {
    "real": 89.614,
    "driver": "Lando NORRIS",
    "model_error": -2.943
   }
  }
 },
 {
  "year": 2024,
  "team": "Mercedes",
  "lineage": "Mercedes",
  "color": "#27F4D2",
  "drivers": [
   "George RUSSELL",
   "Lewis HAMILTON"
  ],
  "params": {
   "mu": 2.1526,
   "cl_a": 3.1902,
   "cd_a": 1.3561,
   "power": 557900.0,
   "drs_factor": 0.7759,
   "traction": 0.3962
  },
  "rmse_kmh": 12.74,
  "laps": {
   "Monza": {
    "real": 79.44,
    "driver": "George RUSSELL",
    "model_error": 0.239
   },
   "Suzuka": {
    "real": 88.766,
    "driver": "Lewis HAMILTON",
    "model_error": -1.501
   },
   "Austin": {
    "real": 92.974,
    "driver": "George RUSSELL",
    "model_error": 0.164
   },
   "Zandvoort": {
    "real": 70.244,
    "driver": "George RUSSELL",
    "model_error": 2.149
   },
   "Sakhir": {
    "real": 89.485,
    "driver": "George RUSSELL",
    "model_error": -2.253
   }
  }
 },
 {
  "year": 2024,
  "team": "RB",
  "lineage": "Racing Bulls",
  "color": "#6692FF",
  "drivers": [
   "Daniel RICCIARDO",
   "Liam LAWSON",
   "Yuki TSUNODA"
  ],
  "params": {
   "mu": 2.2568,
   "cl_a": 2.6126,
   "cd_a": 1.3073,
   "power": 560800.0,
   "drs_factor": 0.7929,
   "traction": 0.3671
  },
  "rmse_kmh": 12.34,
  "laps": {
   "Monza": {
    "real": 80.479,
    "driver": "Daniel RICCIARDO",
    "model_error": -0.139
   },
   "Suzuka": {
    "real": 89.413,
    "driver": "Yuki TSUNODA",
    "model_error": -1.19
   },
   "Austin": {
    "real": 93.339,
    "driver": "Liam LAWSON",
    "model_error": 0.884
   },
   "Zandvoort": {
    "real": 70.955,
    "driver": "Yuki TSUNODA",
    "model_error": 2.315
   },
   "Sakhir": {
    "real": 90.129,
    "driver": "Yuki TSUNODA",
    "model_error": -2.233
   }
  }
 },
 {
  "year": 2024,
  "team": "Red Bull Racing",
  "lineage": "Red Bull Racing",
  "color": "#3671C6",
  "drivers": [
   "Max VERSTAPPEN"
  ],
  "params": {
   "mu": 2.1827,
   "cl_a": 3.1053,
   "cd_a": 1.3073,
   "power": 540300.0,
   "drs_factor": 0.7492,
   "traction": 0.3859
  },
  "rmse_kmh": 12.71,
  "laps": {
   "Monza": {
    "real": 79.662,
    "driver": "Max VERSTAPPEN",
    "model_error": -0.027
   },
   "Suzuka": {
    "real": 88.197,
    "driver": "Max VERSTAPPEN",
    "model_error": -0.911
   },
   "Austin": {
    "real": 92.361,
    "driver": "Max VERSTAPPEN",
    "model_error": 0.799
   },
   "Zandvoort": {
    "real": 70.029,
    "driver": "Max VERSTAPPEN",
    "model_error": 2.321
   },
   "Sakhir": {
    "real": 89.179,
    "driver": "Max VERSTAPPEN",
    "model_error": -1.936
   }
  }
 },
 {
  "year": 2024,
  "team": "Williams",
  "lineage": "Williams",
  "color": "#64C4FF",
  "drivers": [
   "Alexander ALBON"
  ],
  "params": {
   "mu": 2.2586,
   "cl_a": 2.584,
   "cd_a": 1.3898,
   "power": 585100.0,
   "drs_factor": 0.7954,
   "traction": 0.3734
  },
  "rmse_kmh": 12.54,
  "laps": {
   "Monza": {
    "real": 80.299,
    "driver": "Alexander ALBON",
    "model_error": 0.115
   },
   "Suzuka": {
    "real": 89.714,
    "driver": "Alexander ALBON",
    "model_error": -1.397
   },
   "Austin": {
    "real": 94.051,
    "driver": "Alexander ALBON",
    "model_error": 0.174
   },
   "Zandvoort": {
    "real": 70.653,
    "driver": "Alexander ALBON",
    "model_error": 2.645
   },
   "Sakhir": {
    "real": 90.221,
    "driver": "Alexander ALBON",
    "model_error": -2.377
   }
  }
 },
 {
  "year": 2025,
  "team": "Alpine",
  "lineage": "Alpine",
  "color": "#00A1E8",
  "drivers": [
   "Franco COLAPINTO",
   "Pierre GASLY"
  ],
  "params": {
   "mu": 2.371,
   "cl_a": 2.5166,
   "cd_a": 1.3687,
   "power": 572500.0,
   "drs_factor": 0.7959,
   "traction": 0.3602
  },
  "rmse_kmh": 11.68,
  "laps": {
   "Monza": {
    "real": 79.992,
    "driver": "Franco COLAPINTO",
    "model_error": -0.431
   },
   "Spa": {
    "real": 101.633,
    "driver": "Pierre GASLY",
    "model_error": 1.595
   },
   "Suzuka": {
    "real": 87.822,
    "driver": "Pierre GASLY",
    "model_error": -0.806
   },
   "Silverstone": {
    "real": 85.711,
    "driver": "Pierre GASLY",
    "model_error": -0.646
   },
   "Budapest": {
    "real": 75.875,
    "driver": "Franco COLAPINTO",
    "model_error": 0.506
   },
   "Austin": {
    "real": 93.599,
    "driver": "Pierre GASLY",
    "model_error": -0.877
   },
   "Zandvoort": {
    "real": 69.637,
    "driver": "Pierre GASLY",
    "model_error": 2.36
   },
   "Montreal": {
    "real": 72.142,
    "driver": "Franco COLAPINTO",
    "model_error": -0.003
   },
   "Sakhir": {
    "real": 90.216,
    "driver": "Pierre GASLY",
    "model_error": -3.522
   },
   "SaoPaulo": {
    "real": 69.857,
    "driver": "Pierre GASLY",
    "model_error": -2.271
   }
  }
 },
 {
  "year": 2025,
  "team": "Aston Martin",
  "lineage": "Aston Martin",
  "color": "#229971",
  "drivers": [
   "Fernando ALONSO",
   "Lance STROLL"
  ],
  "params": {
   "mu": 2.3823,
   "cl_a": 2.469,
   "cd_a": 1.5621,
   "power": 631000.0,
   "drs_factor": 0.8037,
   "traction": 0.3737
  },
  "rmse_kmh": 12.42,
  "laps": {
   "Monza": {
    "real": 79.362,
    "driver": "Fernando ALONSO",
    "model_error": 0.243
   },
   "Spa": {
    "real": 102.385,
    "driver": "Fernando ALONSO",
    "model_error": 0.968
   },
   "Suzuka": {
    "real": 87.897,
    "driver": "Fernando ALONSO",
    "model_error": -0.899
   },
   "Silverstone": {
    "real": 85.593,
    "driver": "Fernando ALONSO",
    "model_error": -0.414
   },
   "Budapest": {
    "real": 75.129,
    "driver": "Lance STROLL",
    "model_error": 1.084
   },
   "Austin": {
    "real": 93.16,
    "driver": "Fernando ALONSO",
    "model_error": -0.653
   },
   "Zandvoort": {
    "real": 69.366,
    "driver": "Fernando ALONSO",
    "model_error": 2.521
   },
   "Montreal": {
    "real": 71.586,
    "driver": "Fernando ALONSO",
    "model_error": 0.177
   },
   "Sakhir": {
    "real": 91.634,
    "driver": "Fernando ALONSO",
    "model_error": -5.241
   },
   "SaoPaulo": {
    "real": 70.001,
    "driver": "Fernando ALONSO",
    "model_error": -2.419
   }
  }
 },
 {
  "year": 2025,
  "team": "Ferrari",
  "lineage": "Ferrari",
  "color": "#ED1131",
  "drivers": [
   "Charles LECLERC",
   "Lewis HAMILTON"
  ],
  "params": {
   "mu": 2.4159,
   "cl_a": 2.4808,
   "cd_a": 1.4986,
   "power": 625800.0,
   "drs_factor": 0.8121,
   "traction": 0.3581
  },
  "rmse_kmh": 12.13,
  "laps": {
   "Monza": {
    "real": 79.007,
    "driver": "Charles LECLERC",
    "model_error": 0.022
   },
   "Spa": {
    "real": 100.9,
    "driver": "Charles LECLERC",
    "model_error": 1.679
   },
   "Suzuka": {
    "real": 87.299,
    "driver": "Charles LECLERC",
    "model_error": -0.913
   },
   "Silverstone": {
    "real": 85.084,
    "driver": "Lewis HAMILTON",
    "model_error": -0.536
   },
   "Budapest": {
    "real": 75.372,
    "driver": "Charles LECLERC",
    "model_error": 0.377
   },
   "Austin": {
    "real": 92.807,
    "driver": "Charles LECLERC",
    "model_error": -0.748
   },
   "Zandvoort": {
    "real": 69.261,
    "driver": "Lewis HAMILTON",
    "model_error": 2.181
   },
   "Montreal": {
    "real": 71.526,
    "driver": "Lewis HAMILTON",
    "model_error": 0.01
   },
   "Sakhir": {
    "real": 90.175,
    "driver": "Charles LECLERC",
    "model_error": -4.222
   },
   "SaoPaulo": {
    "real": 69.801,
    "driver": "Charles LECLERC",
    "model_error": -2.635
   }
  }
 },
 {
  "year": 2025,
  "team": "Haas F1 Team",
  "lineage": "Haas F1 Team",
  "color": "#9C9FA2",
  "drivers": [
   "Esteban OCON",
   "Oliver BEARMAN"
  ],
  "params": {
   "mu": 2.3517,
   "cl_a": 2.5408,
   "cd_a": 1.494,
   "power": 596700.0,
   "drs_factor": 0.8141,
   "traction": 0.3827
  },
  "rmse_kmh": 11.82,
  "laps": {
   "Spa": {
    "real": 101.525,
    "driver": "Esteban OCON",
    "model_error": 2.061
   },
   "Suzuka": {
    "real": 87.711,
    "driver": "Oliver BEARMAN",
    "model_error": -0.509
   },
   "Silverstone": {
    "real": 85.471,
    "driver": "Oliver BEARMAN",
    "model_error": -0.133
   },
   "Budapest": {
    "real": 75.694,
    "driver": "Oliver BEARMAN",
    "model_error": 0.697
   },
   "Austin": {
    "real": 93.139,
    "driver": "Oliver BEARMAN",
    "model_error": -0.511
   },
   "Zandvoort": {
    "real": 70.197,
    "driver": "Esteban OCON",
    "model_error": 1.847
   },
   "Montreal": {
    "real": 72.306,
    "driver": "Oliver BEARMAN",
    "model_error": -0.264
   },
   "Sakhir": {
    "real": 91.594,
    "driver": "Esteban OCON",
    "model_error": -4.912
   },
   "SaoPaulo": {
    "real": 69.755,
    "driver": "Oliver BEARMAN",
    "model_error": -2.058
   }
  }
 },
 {
  "year": 2025,
  "team": "Kick Sauber",
  "lineage": "Sauber",
  "color": "#01C00E",
  "drivers": [
   "Gabriel BORTOLETO",
   "Nico HULKENBERG"
  ],
  "params": {
   "mu": 2.3816,
   "cl_a": 2.4486,
   "cd_a": 1.5045,
   "power": 624000.0,
   "drs_factor": 0.8039,
   "traction": 0.368
  },
  "rmse_kmh": 12.86,
  "laps": {
   "Monza": {
    "real": 79.323,
    "driver": "Gabriel BORTOLETO",
    "model_error": 0.176
   },
   "Spa": {
    "real": 101.336,
    "driver": "Gabriel BORTOLETO",
    "model_error": 1.92
   },
   "Suzuka": {
    "real": 88.57,
    "driver": "Nico HULKENBERG",
    "model_error": -1.564
   },
   "Silverstone": {
    "real": 86.446,
    "driver": "Gabriel BORTOLETO",
    "model_error": -1.289
   },
   "Budapest": {
    "real": 75.586,
    "driver": "Gabriel BORTOLETO",
    "model_error": 0.744
   },
   "Austin": {
    "real": 93.334,
    "driver": "Nico HULKENBERG",
    "model_error": -0.695
   },
   "Zandvoort": {
    "real": 69.622,
    "driver": "Gabriel BORTOLETO",
    "model_error": 2.363
   },
   "Montreal": {
    "real": 72.183,
    "driver": "Nico HULKENBERG",
    "model_error": -0.345
   },
   "Sakhir": {
    "real": 91.693,
    "driver": "Nico HULKENBERG",
    "model_error": -5.241
   },
   "SaoPaulo": {
    "real": 69.985,
    "driver": "Nico HULKENBERG",
    "model_error": -2.346
   }
  }
 },
 {
  "year": 2025,
  "team": "McLaren",
  "lineage": "McLaren",
  "color": "#F47600",
  "drivers": [
   "Lando NORRIS",
   "Oscar PIASTRI"
  ],
  "params": {
   "mu": 2.3719,
   "cl_a": 2.688,
   "cd_a": 1.4655,
   "power": 592600.0,
   "drs_factor": 0.7853,
   "traction": 0.375
  },
  "rmse_kmh": 12.28,
  "laps": {
   "Monza": {
    "real": 78.869,
    "driver": "Lando NORRIS",
    "model_error": 0.103
   },
   "Spa": {
    "real": 100.562,
    "driver": "Lando NORRIS",
    "model_error": 1.928
   },
   "Suzuka": {
    "real": 86.995,
    "driver": "Lando NORRIS",
    "model_error": -0.777
   },
   "Silverstone": {
    "real": 84.995,
    "driver": "Oscar PIASTRI",
    "model_error": -0.676
   },
   "Budapest": {
    "real": 74.89,
    "driver": "Lando NORRIS",
    "model_error": 0.497
   },
   "Austin": {
    "real": 92.801,
    "driver": "Lando NORRIS",
    "model_error": -1.199
   },
   "Zandvoort": {
    "real": 68.662,
    "driver": "Oscar PIASTRI",
    "model_error": 2.435
   },
   "Montreal": {
    "real": 71.12,
    "driver": "Oscar PIASTRI",
    "model_error": 0.33
   },
   "Sakhir": {
    "real": 89.841,
    "driver": "Oscar PIASTRI",
    "model_error": -4.019
   },
   "SaoPaulo": {
    "real": 69.511,
    "driver": "Lando NORRIS",
    "model_error": -2.652
   }
  }
 },
 {
  "year": 2025,
  "team": "Mercedes",
  "lineage": "Mercedes",
  "color": "#00D7B6",
  "drivers": [
   "George RUSSELL",
   "Kimi ANTONELLI"
  ],
  "params": {
   "mu": 2.4159,
   "cl_a": 2.4547,
   "cd_a": 1.3305,
   "power": 587500.0,
   "drs_factor": 0.8387,
   "traction": 0.3485
  },
  "rmse_kmh": 12.33,
  "laps": {
   "Monza": {
    "real": 79.157,
    "driver": "George RUSSELL",
    "model_error": -0.249
   },
   "Spa": {
    "real": 101.254,
    "driver": "George RUSSELL",
    "model_error": 1.094
   },
   "Budapest": {
    "real": 75.201,
    "driver": "George RUSSELL",
    "model_error": 0.712
   },
   "Austin": {
    "real": 92.826,
    "driver": "George RUSSELL",
    "model_error": -0.556
   },
   "Zandvoort": {
    "real": 69.255,
    "driver": "George RUSSELL",
    "model_error": 2.326
   },
   "Montreal": {
    "real": 70.899,
    "driver": "George RUSSELL",
    "model_error": 0.839
   },
   "Sakhir": {
    "real": 90.009,
    "driver": "George RUSSELL",
    "model_error": -3.867
   },
   "SaoPaulo": {
    "real": 69.685,
    "driver": "Kimi ANTONELLI",
    "model_error": -2.505
   }
  }
 },
 {
  "year": 2025,
  "team": "Racing Bulls",
  "lineage": "Racing Bulls",
  "color": "#6C98FF",
  "drivers": [
   "Isack HADJAR",
   "Liam LAWSON"
  ],
  "params": {
   "mu": 2.3847,
   "cl_a": 2.5061,
   "cd_a": 1.4881,
   "power": 611100.0,
   "drs_factor": 0.7964,
   "traction": 0.3585
  },
  "rmse_kmh": 12.41,
  "laps": {
   "Monza": {
    "real": 79.917,
    "driver": "Isack HADJAR",
    "model_error": -0.426
   },
   "Spa": {
    "real": 101.281,
    "driver": "Isack HADJAR",
    "model_error": 1.936
   },
   "Suzuka": {
    "real": 87.569,
    "driver": "Isack HADJAR",
    "model_error": -0.644
   },
   "Silverstone": {
    "real": 85.864,
    "driver": "Isack HADJAR",
    "model_error": -0.808
   },
   "Budapest": {
    "real": 75.469,
    "driver": "Isack HADJAR",
    "model_error": 0.742
   },
   "Austin": {
    "real": 93.36,
    "driver": "Liam LAWSON",
    "model_error": -0.728
   },
   "Zandvoort": {
    "real": 69.208,
    "driver": "Isack HADJAR",
    "model_error": 2.652
   },
   "Montreal": {
    "real": 71.867,
    "driver": "Isack HADJAR",
    "model_error": 0.084
   },
   "Sakhir": {
    "real": 91.271,
    "driver": "Isack HADJAR",
    "model_error": -4.794
   },
   "SaoPaulo": {
    "real": 69.931,
    "driver": "Isack HADJAR",
    "model_error": -2.358
   }
  }
 },
 {
  "year": 2025,
  "team": "Red Bull Racing",
  "lineage": "Red Bull Racing",
  "color": "#4781D7",
  "drivers": [
   "Max VERSTAPPEN"
  ],
  "params": {
   "mu": 2.4094,
   "cl_a": 2.5428,
   "cd_a": 1.5152,
   "power": 625700.0,
   "drs_factor": 0.8,
   "traction": 0.3522
  },
  "rmse_kmh": 12.77,
  "laps": {
   "Monza": {
    "real": 78.792,
    "driver": "Max VERSTAPPEN",
    "model_error": 0.196
   },
   "Spa": {
    "real": 100.903,
    "driver": "Max VERSTAPPEN",
    "model_error": 1.721
   },
   "Suzuka": {
    "real": 86.983,
    "driver": "Max VERSTAPPEN",
    "model_error": -0.618
   },
   "Silverstone": {
    "real": 84.892,
    "driver": "Max VERSTAPPEN",
    "model_error": -0.388
   },
   "Budapest": {
    "real": 75.547,
    "driver": "Max VERSTAPPEN",
    "model_error": 0.157
   },
   "Austin": {
    "real": 92.51,
    "driver": "Max VERSTAPPEN",
    "model_error": -0.414
   },
   "Zandvoort": {
    "real": 68.925,
    "driver": "Max VERSTAPPEN",
    "model_error": 2.437
   },
   "Montreal": {
    "real": 71.059,
    "driver": "Max VERSTAPPEN",
    "model_error": 0.566
   },
   "Sakhir": {
    "real": 90.423,
    "driver": "Max VERSTAPPEN",
    "model_error": -4.443
   },
   "SaoPaulo": {
    "real": 70.403,
    "driver": "Max VERSTAPPEN",
    "model_error": -3.238
   }
  }
 },
 {
  "year": 2025,
  "team": "Williams",
  "lineage": "Williams",
  "color": "#1868DB",
  "drivers": [
   "Alexander ALBON",
   "Carlos SAINZ"
  ],
  "params": {
   "mu": 2.3562,
   "cl_a": 2.5403,
   "cd_a": 1.5524,
   "power": 614700.0,
   "drs_factor": 0.7873,
   "traction": 0.3836
  },
  "rmse_kmh": 11.6,
  "laps": {
   "Spa": {
    "real": 101.201,
    "driver": "Alexander ALBON",
    "model_error": 2.282
   },
   "Suzuka": {
    "real": 87.615,
    "driver": "Alexander ALBON",
    "model_error": -0.548
   },
   "Silverstone": {
    "real": 85.746,
    "driver": "Carlos SAINZ",
    "model_error": -0.535
   },
   "Budapest": {
    "real": 75.652,
    "driver": "Carlos SAINZ",
    "model_error": 0.578
   },
   "Austin": {
    "real": 93.124,
    "driver": "Carlos SAINZ",
    "model_error": -0.679
   },
   "Zandvoort": {
    "real": 69.472,
    "driver": "Carlos SAINZ",
    "model_error": 2.41
   },
   "Montreal": {
    "real": 71.892,
    "driver": "Alexander ALBON",
    "model_error": -0.06
   },
   "Sakhir": {
    "real": 90.68,
    "driver": "Carlos SAINZ",
    "model_error": -4.227
   },
   "SaoPaulo": {
    "real": 70.053,
    "driver": "Alexander ALBON",
    "model_error": -2.478
   }
  }
 }
]
