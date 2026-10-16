# Appendix: criticality tiers for the production DBC files

Public DBC files carry no security labels, so RQ1 assigns each message a tier from keywords in its name. The rule is implemented in `tier_of()` in `scripts/dbc_analysis.py`. In a real vehicle the OEM would set the tiers from its hazard analysis.

## Rule

1. Convert the message name to upper case.
2. If it contains any **Critical** keyword as a substring, the tier is `CRITICAL`.
3. Otherwise, if it contains any **Normal** keyword as a substring, the tier is `NORMAL`.
4. Otherwise the tier is `LOW`.

Critical is tested first, so `WHEEL_SPEEDS` is Critical although it also contains the Normal keyword `SPEED`, and `GAS_PEDAL` is Critical although it contains `PEDAL`. For a multiplexed message, every selector value gets the tier of the message.

## Keywords

| Tier | Keywords (substring match, upper case) |
|---|---|
| Critical | `WHEEL_SPEED`, `WHEELSPEED`, `BRAKE`, `STEER`, `YAW`, `ACCEL`, `KINEMATIC`, `ABS`, `ESP`, `ESC`, `VSA`, `AIRBAG`, `SRS`, `GAS_PEDAL`, `GAS`, `ACC_`, `LKAS`, `LANE`, `COLLISION` |
| Normal | `ENGINE`, `RPM`, `GEAR`, `TRANSMISSION`, `PCM`, `CRUISE`, `SPEED`, `TORQUE`, `EPS`, `THROTTLE`, `POWERTRAIN`, `MOTOR`, `BATTERY`, `CHARGE`, `REGEN`, `PEDAL` |
| Low | every other message |

Per-tier floors (`sapp/layout.py`): Critical 3-byte tag and 2-byte counter; Normal 2 and 2; Low 2 and 1.

## Resulting tiers

Of the 280 layouts, 51 are Critical, 29 Normal and 200 Low. The Critical and Normal layouts are listed below with the keyword(s) that matched; all other layouts in `data/dbc_layouts.csv` are Low.

### Critical (51 layouts)

| Vehicle | CAN ID | Message | Matched keyword(s) | s | SAPP tag | Mode | Baseline tag |
|---|---|---|---|---|---|---|---|
| Toyota (Prius 2010, PT) | `0x24` | `KINEMATICS` | `KINEMATIC` | 6 | 3 B | multi | 0 B |
| Toyota (Prius 2010, PT) | `0xa6` | `BRAKE` | `BRAKE` | 2 | 4 B | single | 4 B |
| Toyota (Prius 2010, PT) | `0xaa` | `WHEEL_SPEEDS` | `WHEEL_SPEED` | 8 | 3 B | multi | 0 B |
| Toyota (Prius 2010, PT) | `0x226` | `BRAKE_MODULE` | `BRAKE` | 5 | 3 B | multi | 1 B |
| Toyota (Prius 2010, PT) | `0x228` | `ACCELEROMETER` | `ACCEL` | 4 | 3 B | multi | 2 B |
| Toyota (Prius 2010, PT) | `0x230` | `BRAKE_MODULE2` | `BRAKE` | 1 | 5 B | single | 5 B |
| Toyota (Prius 2010, PT) | `0x245` | `GAS_PEDAL` | `GAS_PEDAL`, `GAS` | 1 | 5 B | single | 5 B |
| Toyota (Prius 2010, PT) | `0x260` | `STEER_TORQUE_SENSOR` | `STEER` | 6 | 3 B | multi | 0 B |
| Toyota (Prius 2010, PT) | `0x266` | `STEERING_IPAS` | `STEER` | 6 | 3 B | multi | 0 B |
| Toyota (Prius 2010, PT) | `0x2e4` | `STEERING_LKA` | `STEER` | 5 | 3 B | multi | 1 B |
| Toyota (Prius 2010, PT) | `0x343` | `ACC_CONTROL` | `ACC_` | 2 | 4 B | single | 4 B |
| Toyota (Prius 2010, PT) | `0x614` | `STEERING_LEVERS` | `STEER` | 1 | 5 B | single | 5 B |
| Toyota (Prius 2010, PT) | `0x25` | `STEER_ANGLE_SENSOR` | `STEER` | 4 | 3 B | multi | 2 B |
| Toyota (Prius 2010, PT) | `0x3b7` | `ESP_CONTROL` | `ESP` | 1 | 5 B | single | 5 B |
| Toyota (Prius 2010, PT) | `0x412` | `LKAS_HUD` | `LKAS` | 2 | 4 B | single | 4 B |
| Hyundai (2015 C-CAN) | `0x38a` | `ABS11` | `ABS` | 1 | 5 B | single | 5 B |
| Hyundai (2015 C-CAN) | `0x47f` | `ESP11` | `ESP` | 6 | 3 B | multi | 0 B |
| Hyundai (2015 C-CAN) | `0x340` | `LKAS11` | `LKAS` | 8 | 3 B | multi | 0 B |
| Hyundai (2015 C-CAN) | `0x53e` | `LKAS12` | `LKAS` | 4 | 3 B | multi | 2 B |
| Hyundai (2015 C-CAN) | `0x220` | `ESP12` | `ESP` | 8 | 3 B | multi | 0 B |
| Ford (Fusion 2018, PT) | `0x76` | `Steering_Wheel_Data_CG1` | `STEER` | 8 | 3 B | multi | 0 B |
| Ford (Fusion 2018, PT) | `0x83` | `Steering_Buttons` | `STEER` | 4 | 3 B | multi | 2 B |
| Ford (Fusion 2018, PT) | `0x91` | `Yaw_Data` | `YAW` | 6 | 3 B | multi | 0 B |
| Ford (Fusion 2018, PT) | `0x92` | `Accel_Data` | `ACCEL` | 6 | 3 B | multi | 0 B |
| Ford (Fusion 2018, PT) | `0x217` | `WheelSpeed_CG1` | `WHEELSPEED` | 8 | 3 B | multi | 0 B |
| Ford (Fusion 2018, PT) | `0x3ca` | `Lane_Keep_Assist_Control` | `LANE` | 4 | 3 B | multi | 2 B |
| Ford (Fusion 2018, PT) | `0x3cc` | `Lane_Keep_Assist_Status` | `LANE` | 1 | 5 B | single | 5 B |
| Ford (Fusion 2018, PT) | `0x3d8` | `Lane_Keep_Assist_Ui` | `LANE` | 4 | 3 B | multi | 2 B |
| VW (MQB platform) | `0x122` | `ACC_06` | `ACC_` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x117` | `ACC_10` | `ACC_` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x2a7` | `ACC_13` | `ACC_` | 7 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x2a9` | `ACC_15` | `ACC_` | 4 | 3 B | multi | 2 B |
| VW (MQB platform) | `0x40` | `Airbag_01` | `AIRBAG` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x520` | `Airbag_02` | `AIRBAG` | 4 | 3 B | multi | 2 B |
| VW (MQB platform) | `0x41` | `Airbag_03` | `AIRBAG` | 3 | 3 B | single | 3 B |
| VW (MQB platform) | `0x101` | `ESP_02` | `ESP` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x106` | `ESP_05` | `ESP` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x392` | `ESP_07` | `ESP` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x116` | `ESP_10` | `ESP` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0xb2` | `ESP_19` | `ESP` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x65d` | `ESP_20` | `ESP` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0xfd` | `ESP_21` | `ESP` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x12b` | `GRA_ACC_01` | `ACC_` | 4 | 3 B | multi | 2 B |
| VW (MQB platform) | `0x17f00015` | `KN_Airbag_01` | `AIRBAG` | 2 | 4 B | single | 4 B |
| VW (MQB platform) | `0x1b000015` | `NMH_Airbag_01` | `AIRBAG` | 5 | 3 B | multi | 1 B |
| VW (MQB platform) | `0x11e` | `ESP_08` | `ESP` | 6 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x30c` | `ACC_02` | `ACC_` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x12e` | `ACC_07` | `ACC_` | 7 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x324` | `ACC_04` | `ACC_` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x1ab` | `ESP_33` | `ESP` | 8 | 3 B | multi | 0 B |
| VW (MQB platform) | `0x1a2` | `ESP_15` | `ESP` | 2 | 4 B | single | 4 B |

### Normal (29 layouts)

| Vehicle | CAN ID | Message | Matched keyword(s) | s | SAPP tag | Mode | Baseline tag |
|---|---|---|---|---|---|---|---|
| Toyota (Prius 2010, PT) | `0xb4` | `SPEED` | `SPEED` | 4 | 2 B | single | 2 B |
| Toyota (Prius 2010, PT) | `0x127` | `GEAR_PACKET` | `GEAR` | 4 | 2 B | single | 2 B |
| Toyota (Prius 2010, PT) | `0x1d2` | `PCM_CRUISE` | `PCM`, `CRUISE` | 5 | 2 B | multi | 1 B |
| Toyota (Prius 2010, PT) | `0x262` | `EPS_STATUS` | `EPS` | 3 | 3 B | single | 3 B |
| Toyota (Prius 2010, PT) | `0x1d3` | `PCM_CRUISE_2` | `PCM`, `CRUISE` | 3 | 3 B | single | 3 B |
| Toyota (Prius 2010, PT) | `0x399` | `PCM_CRUISE_SM` | `PCM`, `CRUISE` | 3 | 3 B | single | 3 B |
| Toyota (Prius 2010, PT) | `0x1c4` | `POWERTRAIN` | `POWERTRAIN` | 3 | 3 B | single | 3 B |
| Hyundai (2015 C-CAN) | `0x555` | `FPCM11` | `PCM` | 2 | 4 B | single | 4 B |
| Ford (Fusion 2018, PT) | `0x165` | `Cruise_Status` | `CRUISE` | 3 | 3 B | single | 3 B |
| Ford (Fusion 2018, PT) | `0x204` | `EngineData_14` | `ENGINE` | 2 | 4 B | single | 4 B |
| VW (MQB platform) | `0x17f0007c` | `KN_EMotor_01` | `MOTOR` | 2 | 4 B | single | 4 B |
| VW (MQB platform) | `0x107` | `Motor_04` | `MOTOR` | 7 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x640` | `Motor_07` | `MOTOR` | 8 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x647` | `Motor_09` | `MOTOR` | 7 | 2 B | multi | 0 B |
| VW (MQB platform) | `0xa7` | `Motor_11` | `MOTOR` | 8 | 2 B | multi | 0 B |
| VW (MQB platform) | `0xa8` | `Motor_12` | `MOTOR` | 8 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x3be` | `Motor_14` | `MOTOR` | 6 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x65f` | `Motor_16` | `MOTOR` | 5 | 2 B | multi | 1 B |
| VW (MQB platform) | `0x32c` | `Motor_17` | `MOTOR` | 5 | 2 B | multi | 1 B |
| VW (MQB platform) | `0x670` | `Motor_18` | `MOTOR` | 3 | 3 B | single | 3 B |
| VW (MQB platform) | `0x121` | `Motor_20` | `MOTOR` | 8 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x3c7` | `Motor_26` | `MOTOR` | 7 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x641` | `Motor_Code_01` | `MOTOR` | 8 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x9d` | `Motor_Hybrid_01` | `MOTOR` | 7 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x32b` | `Motor_Hybrid_02` | `MOTOR` | 4 | 2 B | single | 2 B |
| VW (MQB platform) | `0x1b00007c` | `NMH_EMotor_01` | `MOTOR` | 6 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x32a` | `LH_EPS_01` | `EPS` | 6 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x9f` | `LH_EPS_03` | `EPS` | 8 | 2 B | multi | 0 B |
| VW (MQB platform) | `0x187` | `Motor_EV_01` | `MOTOR` | 8 | 2 B | multi | 0 B |
