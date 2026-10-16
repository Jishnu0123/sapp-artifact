# Source of the DBC files

The five DBC files in this folder are unmodified copies from OpenDBC
(https://github.com/commaai/opendbc), folder `opendbc/dbc/`, at commit
`f95568e03cc5de650b7935c18ac56ee347caaae2` (15 July 2026). They are
redistributed under the OpenDBC MIT licence (`LICENSE` in this folder).

| Vehicle in the paper | File |
|---|---|
| Toyota Prius 2010 (PT) | `toyota_prius_2010_pt.dbc` |
| Honda/Acura ILX 2016 | `acura_ilx_2016_nidec.dbc` |
| Hyundai 2015 (C-CAN) | `hyundai_2015_ccan.dbc` |
| Ford Fusion 2018 (PT) | `ford_fusion_2018_pt.dbc` |
| Volkswagen MQB | `vw_mqb.dbc` |

To fetch them from upstream instead: `bash scripts/fetch_opendbc.sh`.
