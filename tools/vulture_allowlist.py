"""What vulture reports as unused in ``src/lfs_telemetry`` and is not dead (RED-03).

vulture only sees the code it is given. It cannot know that Qt calls an
overridden method, that a dataclass field is part of a record somebody
else reads, or that a function is there for the scripts, the tests or a
user of the library. Every such name is listed here with the reason it
stays, so the report itself can be kept empty and a new entry in it
means new dead code:

    python -m vulture src/lfs_telemetry tools/vulture_allowlist.py \\
        --min-confidence 60 --exclude "*/experimental/*"

must print nothing (``--min-confidence 80`` prints nothing even without
this file). When it reports a name: delete the code if nothing uses it,
or add the name here with its reason if something vulture cannot see
does. Remove an entry when the code it names goes.

vulture matches by name, so one entry covers every definition with that
name; the comment says which one it was added for. This file is read by
vulture, never run: ``_`` stands for "some object".
"""

# ruff: noqa


# ---------------------------------------------------------------------------
# Called by Qt or by the standard library, not by our code
# ---------------------------------------------------------------------------

# app/observer_server.py
_.daemon_threads  # variable. read by socketserver: request threads end with the program
_.allow_reuse_address  # variable. read by socketserver when the port is bound
_.server_version  # variable. read by http.server for the Server header
_.sys_version  # variable. read by http.server for the Server header
_.do_GET  # method. called by http.server for a GET request
_.do_HEAD  # method. called by http.server for a HEAD request
_.log_message  # method. called by http.server for every request

# cli/_common.py
_.writable  # method. io protocol method of the protected stream

# studio/charts/multi_chart.py
_.eventFilter  # method. Qt override or handler (or an argument of one)

# studio/models/captures_model.py
_.columnCount  # method. Qt override or handler (or an argument of one)
_.headerData  # method. Qt override or handler (or an argument of one)

# studio/widgets/setup_page.py
_.dragEnterEvent  # method. Qt override or handler (or an argument of one)
_.dropEvent  # method. Qt override or handler (or an argument of one)

# studio/widgets/live_modules/_base.py
_.mousePressEvent  # method. Qt override or handler (or an argument of one)
_.mouseMoveEvent  # method. Qt override or handler (or an argument of one)
_.mouseReleaseEvent  # method. Qt override or handler (or an argument of one)
_.paintEvent  # method. Qt override or handler (or an argument of one)

# ---------------------------------------------------------------------------
# InSim / OutSim / OutGauge: the protocol as LFS documents it. The tables are
# complete on purpose, and a decoded packet keeps every field it carries.
# ---------------------------------------------------------------------------

# telemetry/protocol/packets.py
display1  # variable. decoded packet field. Read by: tests (_capture_file.py, _capture_sim.py, ...)
display2  # variable. decoded packet field. Read by: tests (_capture_file.py, _capture_sim.py, ...)
ISP_NONE  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_VER  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_PING  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_REPLY  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_SCP  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_GTM  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_ISM  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_RES  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_NLP  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_MCI  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_REO  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_AXI  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_AXC  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_RIP  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_NCI  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_ALC  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_AXM  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_SLC  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_MAL  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_PLH  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_IPB  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
TINY_LCL  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
SMALL_NONE  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
SMALL_SSP  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py, test_packets.py)
SMALL_SSG  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
SMALL_TMS  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
SMALL_STP  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
SMALL_RTP  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py, test_protocol_wire.py)
SMALL_NLI  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
SMALL_ALC  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
SMALL_LCS  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
SMALL_LCL  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
SMALL_AII  # variable. InSim.txt constant (complete table). Read by: tests (_wire.py)
VOTE_NONE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
VOTE_END  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
VOTE_RESTART  # variable. InSim.txt constant (complete table). Read by: tests (test_packets.py, test_protocol_wire.py, ...)
VOTE_QUALIFY  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PITLANE_EXIT  # variable. InSim.txt constant (complete table). Read by: tests (test_packets.py, test_protocol_wire.py)
PITLANE_ENTER  # variable. InSim.txt constant (complete table). Read by: tests (test_packets.py, test_protocol_wire.py, ...)
PITLANE_NO_PURPOSE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PITLANE_DT  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PITLANE_SG  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISF_NLP  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISF_AXM_LOAD  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISF_AXM_EDIT  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISF_REQ_JOIN  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
SETF_SYMM_WHEELS  # variable. InSim.txt constant (complete table). Read by: tests (test_packets.py, test_protocol_wire.py)
SETF_TC_ENABLE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
SETF_ABS_ENABLE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISS_DIALOG  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISS_SHIFTU_FOLLOW  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISS_SHIFTU_NO_OPT  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISS_SHOW_2D  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISS_MULTI  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py, test_race_context.py)
ISS_MPSPEEDUP  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISS_WINDOWED  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISS_SOUND_MUTE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISS_VIEW_OVERRIDE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISS_VISIBLE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
ISS_TEXT_ENTRY  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
VIEW_FOLLOW  # variable. InSim.txt constant (complete table). Read by: tests (test_live_udp.py, test_protocol_wire.py)
VIEW_HELI  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
VIEW_CAM  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
VIEW_ANOTHER  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PTYPE_FEMALE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
decode_dash_lights  # function. packet API helper. Read by: tests (test_extended_telemetry.py, test_protocol_wire.py); scripts (live_inspect.py); docs (README.md)
OBH_LAYOUT_OBJECT  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
OBH_CAN_MOVE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
OBH_WAS_MOVING  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
OBH_ON_SPOT  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
CCI_OOB  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
CCI_LAG  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
CCI_FIRST  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
CCI_LAST  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PSE_NOTHING  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
decode_host_flags  # function. packet API helper. Read by: tests (test_protocol_wire.py)
race_laps_kind  # function. packet API helper. Read by: tests (test_protocol_wire.py)
FLG_BLUE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
FLG_YELLOW  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
penalty_reason_name  # function. packet API helper. No reference in the repository: kept as part of the record or API it belongs to
PIF_LEFTSIDE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_RESERVED_2  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_RESERVED_4  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_AUTOGEARS  # variable. InSim.txt constant (complete table). Read by: tests (test_packets.py, test_protocol_wire.py)
PIF_SHIFTER  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_FLEXIBLE_STEER  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_HELP_B  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_AXIS_CLUTCH  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_INPITS  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_AUTOCLUTCH  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_MOUSE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_KB_NO_HELP  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_KB_STABILISED  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
PIF_CUSTOM_VIEW  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
cim_mode_name  # function. packet API helper. No reference in the repository: kept as part of the record or API it belongs to
GRG_INFO  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
GRG_COLOURS  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
GRG_BRAKE_TC  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
GRG_SUSP  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
GRG_STEER  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
GRG_DRIVE  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
GRG_TYRES  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
GRG_AERO  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
GRG_PASS  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
CSC_STOP  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
CSC_START  # variable. InSim.txt constant (complete table). Read by: tests (test_protocol_wire.py)
replay_speed  # variable. decoded packet field. Read by: tests (test_protocol_wire.py, test_race_context.py)
num_players  # variable. decoded packet field. Read by: tests (test_insim_client.py, test_packets.py, ...); scripts (live_inspect.py)
num_connections  # variable. decoded packet field. Read by: tests (test_packets.py, test_protocol_wire.py, ...)
num_finished  # variable. decoded packet field. Read by: tests (test_packets.py, test_protocol_wire.py, ...)
skin_name  # variable. decoded packet field. Read by: tests (test_extended_telemetry.py, test_protocol_wire.py, ...)
rear_wheel_adjust  # variable. decoded packet field. Read by: tests (test_extended_telemetry.py, test_protocol_wire.py, ...)
front_wheel_adjust  # variable. decoded packet field. Read by: tests (test_extended_telemetry.py, test_protocol_wire.py, ...)
set_flags  # variable. decoded packet field. Read by: tests (test_extended_telemetry.py, test_packets.py, ...)
car_direction_rad  # variable. decoded packet field. Read by: tests (test_extended_telemetry.py, test_protocol_wire.py)
car_heading_rad  # variable. decoded packet field. Read by: tests (test_extended_telemetry.py, test_protocol_wire.py)
car_x_m  # variable. decoded packet field. Read by: tests (test_extended_telemetry.py, test_protocol_wire.py)
car_y_m  # variable. decoded packet field. Read by: tests (test_extended_telemetry.py, test_protocol_wire.py)
direction_rad  # variable. decoded packet field. Read by: tests (_snapshot_cases.py, test_detect_monitor_features.py, ...)
closing_speed_ms  # variable. decoded packet field. Read by: tests (test_context_snapshot.py, test_extended_telemetry.py, ...)
contact_direction_rad  # variable. decoded packet field. Read by: tests (test_context_snapshot.py, test_extended_telemetry.py, ...)
contact_heading_rad  # variable. decoded packet field. Read by: tests (test_context_snapshot.py, test_extended_telemetry.py, ...)
contact_speed_ms  # variable. decoded packet field. Read by: tests (test_context_snapshot.py, test_extended_telemetry.py, ...)
map_x_m  # variable. decoded packet field. Read by: tests (test_context_snapshot.py, test_extended_telemetry.py, ...)
map_y_m  # variable. decoded packet field. Read by: tests (test_context_snapshot.py, test_extended_telemetry.py, ...)
map_z_m  # variable. decoded packet field. Read by: tests (test_context_snapshot.py, test_extended_telemetry.py, ...)
object_index  # variable. decoded packet field. Read by: tests (test_context_snapshot.py, test_extended_telemetry.py, ...)
user_name  # variable. decoded packet field. Read by: tests (test_lfs_text.py, test_packets.py, ...)
accel_forward  # variable. decoded packet field. Read by: tests (test_protocol_wire.py)
accel_right  # variable. decoded packet field. Read by: tests (test_protocol_wire.py)
total_time_ms  # variable. decoded packet field. Read by: tests (test_protocol_wire.py, test_race_context.py)
penalty_seconds  # variable. decoded packet field. Read by: tests (test_protocol_wire.py, test_race_context.py)
old_connection_id  # variable. decoded packet field. Read by: tests (test_protocol_wire.py, test_race_context.py)
old_penalty  # variable. decoded packet field. Read by: tests (test_protocol_wire.py, test_race_context.py)

# ---------------------------------------------------------------------------
# Fields of LFS files and of the records made from them: what a file holds
# is decoded whole, whether or not the application uses it today.
# ---------------------------------------------------------------------------

# telemetry/car_info_bin.py
unsprung_mass_kg  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py, suspension.py)
tyre_width_m  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
sidewall_height_prop  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
rim_radius_m  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
rim_width_m  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
spring_const  # variable. CAR_info.bin field. Read by: tests (test_car_info_bin.py, test_setup_overrides.py); experimental (setup_overrides.py, setup_tab.py, ...)
damping_comp  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_overrides.py, setup_tab.py, ...)
damping_rebound  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_overrides.py, setup_tab.py, ...)
camber_rad  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_overrides.py, setup_tab.py)
inclination_rad  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
caster_rad  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
scrub_radius_m  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
moment_inertia  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py)
susp_deflection_m  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py)
max_susp_deflection_m  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
tyre_vert_spring  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py, suspension.py)
tyre_vert_deflection  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py)
tyre_pressure_kpa  # variable. CAR_info.bin field. Read by: tests (test_car_info_bin.py, test_setup_overrides.py); experimental (setup_overrides.py, setup_tab.py)
toe_in_rad  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_overrides.py, setup_tab.py)
fuel_tank_x_m  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
fuel_tank_y_m  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
fuel_tank_z_m  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
max_torque_nm  # variable. CAR_info.bin field. Read by: tests (test_car_info_bin.py, test_setup_overrides.py); experimental (setup_tab.py)
max_torque_rpm  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
max_power_kw  # variable. CAR_info.bin field. Read by: tests (test_car_info_bin.py, test_setup_overrides.py); experimental (setup_tab.py)
max_power_rpm  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_tab.py)
fuel_capacity_l  # variable. CAR_info.bin field. Read by: tests (test_car_info_bin.py, test_setup_overrides.py); experimental (setup_editor_tab.py, setup_overrides.py, ...)
drivetrain_efficiency  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_editor_tab.py, setup_overrides.py, ...)
brake_strength_nm  # variable. CAR_info.bin field. Read by: tests (test_setup_overrides.py); experimental (setup_editor_tab.py, setup_overrides.py, ...)
brake_balance_front  # variable. CAR_info.bin field. Read by: tests (test_car_info_bin.py, test_setup_overrides.py); experimental (setup_editor_tab.py, setup_overrides.py, ...)

# telemetry/raf.py
max_deflect_m  # variable. RAF file field. Read by: tests (test_raf_reader.py)
spring_n_per_m  # variable. RAF file field. Read by: tests (test_raf_reader.py); scripts (synth_stint_v2.py)
damping_bump_ns_per_m  # variable. RAF file field. Read by: tests (test_raf_reader.py)
damping_rebound_ns_per_m  # variable. RAF file field. Read by: tests (test_raf_reader.py)
max_brake_torque_nm  # variable. RAF file field. Read by: tests (test_raf_reader.py)
hlvc_legal  # variable. RAF file field. No reference in the repository: kept as part of the record or API it belongs to
rear_antiroll_n_per_m  # variable. RAF file field. Read by: tests (test_raf_reader.py)
front_antiroll_n_per_m  # variable. RAF file field. Read by: tests (test_raf_reader.py)
source_blocks  # variable. RAF file field. Read by: tests (test_raf_import.py)

# telemetry/track/geom3d.py
polygon_xy  # variable. geometry record field. Read by: tests (test_smx_geom3d.py)
normal_xy  # variable. geometry record field. Read by: tests (test_smx_geom3d.py)
height_datum_m  # variable. geometry record field. Read by: tests (test_terrain_profile.py)

# telemetry/track/knw.py
offset_delta  # variable. SMX / KNW / PIN field. No reference in the repository: kept as part of the record or API it belongs to
_.speed_metric_a_kmh  # property. SMX / KNW / PIN field. Read by: tests (test_knw.py)
_.speed_metric_b_kmh  # property. SMX / KNW / PIN field. No reference in the repository: kept as part of the record or API it belongs to

# telemetry/track/pin.py
_.bbox  # property. SMX / KNW / PIN field. Read by: tests (test_enrich.py, test_pin.py, ...); scripts (racing_line_view.py); docs (README.md, README.md); experimental (track_enrich.py)

# telemetry/track/pth.py
PATHF_RECT  # variable. PTH format flag (complete table). Read by: tests (track_builders.py)
PATHF_ROUTE  # variable. PTH format flag (complete table). Read by: tests (test_pth_synthetic.py, track_builders.py)
PATHF_ALLOW_FLIP  # variable. PTH format flag (complete table). Read by: tests (test_pth_synthetic.py, track_builders.py)
NF_LEFT  # variable. PTH format flag (complete table). No reference in the repository: kept as part of the record or API it belongs to
NF_RIGHT  # variable. PTH format flag (complete table). No reference in the repository: kept as part of the record or API it belongs to
NF_HIGH  # variable. PTH format flag (complete table). No reference in the repository: kept as part of the record or API it belongs to
NF_WALLED  # variable. PTH format flag (complete table). Read by: tests (test_pth_synthetic.py)
raw_header  # variable. PthPath / TrackProfile field. Read by: tests (test_pth.py)
start_pos  # variable. PthPath / TrackProfile field. Read by: tests (test_pth_synthetic.py, track_builders.py)
start_heading_rad  # variable. PthPath / TrackProfile field. Read by: tests (test_pth_synthetic.py)
surface_fractions  # variable. PthPath / TrackProfile field. Read by: tests (test_smx_geom3d.py)
surface_classes  # variable. PthPath / TrackProfile field. Read by: tests (test_smx_geom3d.py)
apex_visibility_m  # variable. PthPath / TrackProfile field. Read by: tests (test_smx_geom3d.py)
barrier_left_m  # variable. PthPath / TrackProfile field. Read by: experimental (track_enrich.py)
barrier_right_m  # variable. PthPath / TrackProfile field. Read by: experimental (track_enrich.py)
effective_width_m  # variable. PthPath / TrackProfile field. Read by: experimental (track_enrich.py)
los_apex_m  # variable. PthPath / TrackProfile field. No reference in the repository: kept as part of the record or API it belongs to

# telemetry/track/smx.py
smx_version  # variable. SMX / KNW / PIN field. Read by: tests (test_smx_geom3d.py, test_smx_parser.py, ...)
game_version  # variable. SMX / KNW / PIN field. Read by: tests (test_smx_geom3d.py, test_track_fast_paths.py, ...)
game_revision  # variable. SMX / KNW / PIN field. Read by: tests (test_smx_geom3d.py, test_track_fast_paths.py, ...)
ground_rgb  # variable. SMX / KNW / PIN field. Read by: tests (test_smx_geom3d.py, test_smx_parser.py, ...)
_.num_vertices  # property. SMX / KNW / PIN field. Read by: tests (test_smx_geom3d.py, test_smx_parser.py, ...)

# telemetry/setup_file.py
ride_height_m  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
bump_damping_ns_per_m  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
rebound_damping_ns_per_m  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
toe_deg  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
caster_deg  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
camber_left_deg  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
camber_right_deg  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
pressure_left_kpa  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
pressure_right_kpa  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
diff_preload_nm  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
diff_viscous_torque  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
diff_coast_lock_pct  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
format_version  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
asymmetric  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
abs_on  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
traction_control_on  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
tyre_brand  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
handbrake_strength_nm  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
engine_brake_reduction  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
front_wing_deg  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
rear_wing_deg  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
parallel_steer_pct  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
centre_diff_type  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
centre_diff_viscous_torque  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
centre_diff_front_pct  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
traction_control_slip  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
traction_control_engage_speed  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
voluntary_mass_kg  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)
voluntary_intake_restriction_pct  # variable. SET field (an LFS set-up file). Read by: tests (test_setup_file.py)

# ---------------------------------------------------------------------------
# Fields of the records the capture and the analysis hand out
# ---------------------------------------------------------------------------

# telemetry/gearing.py
full_throttle_s  # variable. GearReview field. Read by: tests (test_gearing.py)
best_upshifts  # variable. GearReview field. Read by: tests (test_gearing.py)
limit_rpm  # variable. GearReview field. Read by: tests (test_gearing.py)

# app/capture_runner.py
partial_laps  # variable. capture status field. Read by: tests (test_capture_events.py, test_capture_runner.py)
lap_files  # variable. capture status field. Read by: tests (test_capture_events.py, test_capture_meta.py, ...)
last_lap_file  # variable. capture status field. Read by: tests (test_capture_events.py)

# studio/vr/openvr_overlay.py
scene_app_pid  # variable. VRRuntimeStatus field. No reference in the repository: kept as part of the record or API it belongs to

# telemetry/catalog.py
mtime  # variable. CaptureInfo field. Read by: tests (test_captures_dock.py, test_catalog.py, ...)

# telemetry/lap_slicer.py
sealed  # variable. LapRecord / LapEvent field. Read by: tests (test_capture_files.py, test_lap_slicer.py)
start_idx  # variable. LapRecord / LapEvent field. Read by: tests (test_lap_slicer.py, test_reslice.py)
end_idx  # variable. LapRecord / LapEvent field. Read by: tests (test_lap_slicer.py, test_reslice.py)

# telemetry/lap_summary.py
elapsed_time_ms  # variable. LapRecord field, exported by to_dict(). Read by: tests (test_extended_telemetry.py, test_packets.py, ...)
split1_ms  # variable. LapRecord field, exported by to_dict(). Read by: tests (test_extended_telemetry.py, test_theoretical_best.py)
split2_ms  # variable. LapRecord field, exported by to_dict(). Read by: tests (test_extended_telemetry.py, test_theoretical_best.py)
split3_ms  # variable. LapRecord field, exported by to_dict(). No reference in the repository: kept as part of the record or API it belongs to
fuel_pct_end  # variable. LapRecord field, exported by to_dict(). Read by: tests (test_extended_telemetry.py, test_race_context.py, ...)
fuel_pct_used  # variable. LapRecord field, exported by to_dict(). Read by: tests (test_extended_telemetry.py, test_race_context.py, ...)
invalid_speed_ms  # variable. LapRecord field, exported by to_dict(). No reference in the repository: kept as part of the record or API it belongs to
tyre_compounds  # variable. LapRecord field, exported by to_dict(). Read by: tests (test_extended_telemetry.py)
pit_stop_in_lap  # variable. LapRecord field, exported by to_dict(). No reference in the repository: kept as part of the record or API it belongs to
pit_work  # variable. LapRecord field, exported by to_dict(). No reference in the repository: kept as part of the record or API it belongs to
pit_fuel_add  # variable. LapRecord field, exported by to_dict(). No reference in the repository: kept as part of the record or API it belongs to

# telemetry/live_publisher.py
relative_speed_ms  # variable. RadarCar field, left out of to_dict() on purpose (RED-08). Read by: tests (test_live_publisher.py)

# telemetry/protocol/insim.py
_.completed  # property. RaceContext / PitStop state. Read by: tests (test_live_snapshot_contract.py, test_live_values.py); docs (MANUAL.en.md, README.md)
lfs_product  # variable. RaceContext / PitStop state. Read by: tests (test_insim_client.py, test_live_lfs_integration.py, ...)
allowed_mods  # variable. RaceContext / PitStop state. No reference in the repository: kept as part of the record or API it belongs to
last_vote_action  # variable. RaceContext / PitStop state. Read by: tests (test_race_context.py)

# telemetry/track/segments.py
s_start_m  # variable. TrackSegment field. Read by: scripts (racing_line_view.py)
s_end_m  # variable. TrackSegment field. Read by: scripts (racing_line_view.py)
mean_radius_m  # variable. TrackSegment field. Read by: tests (test_segment_track_synthetic.py)
mean_slope_pct  # variable. TrackSegment field. No reference in the repository: kept as part of the record or API it belongs to
mean_curvature  # variable. TrackSegment field. Read by: tests (test_segment_track_synthetic.py)

# telemetry/traffic.py
view_position  # variable. TrafficSnapshot field. Read by: tests (_live_fixtures.py, test_extended_telemetry.py, ...)
view_lap  # variable. TrafficSnapshot field. Read by: tests (_live_fixtures.py, test_live_snapshot_contract.py, ...)
view_speed_ms  # variable. TrafficSnapshot field. Read by: tests (_live_fixtures.py, test_live_snapshot_contract.py)
closing_speed_to_ahead_ms  # variable. TrafficSnapshot field. Read by: tests (test_extended_telemetry.py)
closing_speed_to_behind_ms  # variable. TrafficSnapshot field. No reference in the repository: kept as part of the record or API it belongs to

# ---------------------------------------------------------------------------
# Public API of the telemetry library with no caller inside the application
# ---------------------------------------------------------------------------

# capture/status.py
EVENTS  # variable. capture event contract. Read by: tests (test_capture_events.py)
_.subscribe  # method. capture event contract. Read by: tests (test_capture_session.py, test_insim_client.py)

# telemetry/car_calibration.py
_.spec_for  # method. public API. Read by: tests (test_car_calibration.py); scripts (racing_line_view.py)

# telemetry/catalog.py
_.counts_as_lap  # property. public API. Read by: tests (test_catalog.py)

# telemetry/lap.py
_.from_dataframe  # method. public API. Read by: tests (_tab_fixtures.py, test_basic_outsim.py, ...)
_.reset_cache  # method. public API. Read by: tests (test_lap_axis.py, test_lap_cache.py)
_.lap_window  # method. public API. Read by: tests (test_lap_axis.py)
_.track_map  # method. public API. Read by: tests (test_lap_trace.py, test_pth_synthetic.py, ...); docs (README.md, README.md)
_.channel_vs_distance  # method. public API. Read by: tests (test_lap_axis.py, test_motec_helpers.py)

# telemetry/lap_files.py
lap_index_of  # function. public API. Read by: tests (test_capture_events.py)

# telemetry/live.py
_.unpaired_datagrams  # property. public API. Read by: tests (test_live_udp.py)

# telemetry/node_delta.py
_.has_reference  # property. public API. Read by: tests (test_capture_session.py, test_node_delta.py)

# telemetry/observables.py
_.mu_lat_at  # method. public API. Read by: tests (test_friction_use.py)
CAR_DATA_LAYERS  # variable. public API. Read by: tests (test_car_data.py)
reload_car_registry  # function. public API. Read by: tests (test_car_data.py)

# telemetry/replay.py
_sample_to_row  # function. public API. Read by: tests (test_outsim2_pipeline.py)

# telemetry/sectors.py
_.length_m  # property. public API. Read by: tests (_workbook_fixtures.py, lap_builders.py, ...); scripts (racing_line_view.py, track_view.py); experimental (mods.py)

# telemetry/stint.py
_.from_dir  # method. public API. Read by: docs (README.md)
_.theoretical_best_trace  # method. public API. Read by: tests (test_stint.py)
_.sector_times_per_lap  # method. public API. Read by: tests (test_sectors_track_map.py, test_stint.py, ...)
_.mark_lap_invalid  # method. public API. Read by: tests (test_detect_monitor_features.py, test_stint.py); docs (README.md)
_.mark_invalid_from_records  # method. public API. Read by: tests (test_detect_monitor_features.py); docs (README.md)
_.race_start_lap_indices  # method. public API. Read by: tests (test_detect_monitor_features.py); docs (README.md)
_.average_lap_time  # method. public API. Read by: tests (test_detect_monitor_features.py, test_stint.py); docs (README.md)
_.fuel_usage  # method. public API. Read by: tests (test_detect_monitor_features.py, test_stint.py)

# telemetry/track/geom3d.py
_.save_npz  # method. heightmap cache on disk. Read by: tests (test_smx_geom3d.py)
_.load_npz  # method. heightmap cache on disk. Read by: tests (test_smx_geom3d.py)

# telemetry/track/overlay.py
_.world_to_pixel  # method. public API. Read by: tests (test_track_overlay_placement.py)

# telemetry/track/pin.py
find_env_for_xy  # function. public API. Read by: tests (test_pin.py)

# telemetry/track/pth.py
_.pit0_slice  # property. track API. Read by: tests (test_pth_synthetic.py)
_.pit1_slice  # property. track API. Read by: tests (test_pth_synthetic.py)
_.total_length_m  # property. track API. Read by: tests (test_enrich.py, test_pth.py, ...); scripts (track_view.py)
_.finish_index  # property. track API. Read by: tests (test_pth_synthetic.py)
_.total_climb_m  # property. track API. Read by: tests (test_pth_synthetic.py); scripts (racing_line_view.py)
_.elevation_range_m  # property. track API. Read by: tests (test_pth.py, test_smx_parser.py); scripts (racing_line_view.py, track_view.py)
list_path_files  # function. track API. Read by: tests (test_enrich.py, test_pth.py, ...); scripts (racing_line_view.py, track_view.py); experimental (track_enrich.py)

# telemetry/track/racing_line.py
compute_edges  # function. public API. Read by: tests (test_racing_line.py, test_racing_line_synthetic.py); scripts (racing_line_view.py); docs (README.md)
compute_target_speed  # function. public API. Read by: tests (test_node_distance_table.py, test_racing_line.py, ...); scripts (racing_line_view.py); docs (README.md)
compute_geometric_line  # function. public API. Read by: tests (test_node_distance_table.py, test_racing_line.py, ...); scripts (racing_line_view.py); docs (README.md)

# telemetry/track_map.py
_.n_samples  # property. public API. Read by: tests (test_lap_trace.py)
_.supports  # method. public API. Read by: tests (test_lap_trace.py); experimental (mods.py)
_.from_pth  # method. public API. Read by: tests (test_pth_synthetic.py); experimental (track_enrich.py)
_.xy_at_distance  # method. public API. Read by: tests (test_lap_trace.py, test_pth_synthetic.py, ...)
_.to_dataframe  # method. public API. Read by: tests (test_sectors_track_map.py)

# ---------------------------------------------------------------------------
# What only the tests look at: how they see what a widget or a worker did
# ---------------------------------------------------------------------------

# app/observer_server.py
_.requests_served  # method. inspection hook. Read by: tests (test_observer_server.py)

# logging_setup.py
current_log_file  # function. inspection hook. Read by: tests (test_logging_setup.py)

# studio/charts/lap_legend.py
_.lap_names  # method. inspection hook. Read by: tests (test_lap_legend.py, test_session_restore.py, ...)
_.reference_name  # method. inspection hook. Read by: tests (test_lap_legend.py, test_workbook_tab.py)

# studio/charts/xy_panel.py
_.point_counts  # method. inspection hook. Read by: tests (test_workbook_tab.py, test_xy_panel.py)
_.ring_radii  # method. inspection hook. Read by: tests (test_xy_panel.py)
_.legend_names  # method. inspection hook. Read by: tests (test_multi_chart.py)
_.bar_values  # method. inspection hook. Read by: tests (test_bar_panel.py)

# studio/widgets/question_page.py
_.delta_chart  # method. inspection hook. Read by: tests (test_question_page.py)
_.tile_texts  # method. inspection hook. Read by: tests (test_question_page.py)
_.reference_text  # method. inspection hook. Read by: tests (test_reference_lap.py)
_.corner_tables  # method. inspection hook. Read by: tests (test_question_page.py)

# studio/widgets/corner_table.py
_.cell_text  # method. inspection hook. Read by: tests (test_corner_table.py, test_question_page.py)

# telemetry/corner_report.py
_.min_speed_at_m  # field of CornerFigures: where the lowest speed of a corner was. Read by: tests (test_corner_report.py)

# studio/models/captures_model.py
_.set_captures  # method. inspection hook. Read by: tests (test_captures_dock.py)
_.row_of  # method. inspection hook. Read by: tests (test_captures_dock.py)

# studio/models/lap_loader.py
_.request_many  # method. inspection hook. Read by: tests (test_lap_loader.py)
_.is_loading  # method. inspection hook. Read by: tests (test_lap_loader.py)
_.wait_idle  # method. inspection hook. Read by: tests (test_lap_loader.py)

# studio/vr/lfs_vr_mode.py
_.locates  # attribute. inspection hook. Read by: tests (test_live_repaint.py); experimental (setup_tab.py)
_.parses  # attribute. inspection hook. Read by: tests (test_knw.py, test_live_repaint.py, ...); experimental (track_enrich.py)

# studio/vr/vr_mirror.py
_.is_available  # property. inspection hook. Read by: tests (test_vr_mirror.py)

# studio/widgets/_plot_items.py
_.world_rect  # method. inspection hook. Read by: tests (test_track_docks_rebuilds.py, test_track_map_layers.py)
_.chip_rect  # method. inspection hook. Read by: tests (test_track_map_layers.py)

# studio/widgets/captures_dock.py
_.wait_until_indexed  # method. inspection hook. Read by: tests (test_captures_dock.py)

# studio/widgets/help_dialog.py
_._browser  # attribute. inspection hook. Read by: tests (test_help_dialog.py)

# studio/widgets/live_data_source.py
_.reads  # attribute. inspection hook. Read by: tests (_dock_fixtures.py, _tab_fixtures.py, ...); scripts (synth_stint_v2.py); docs (CHANGELOG.md, MANUAL.en.md, ...)
_.has_viewers  # property. inspection hook. Read by: tests (test_live_shared_source.py)

# studio/widgets/live_modules/_base.py
_.paint_count  # attribute. inspection hook. Read by: tests (test_live_repaint.py)
_.is_locked  # property. inspection hook. Read by: tests (test_live_overlay_usability.py)

# studio/widgets/live_modules/session.py
_.compact_mode  # method. inspection hook. Read by: tests (test_live_overlay_usability.py)

# studio/widgets/observer_tab.py
_.is_serving  # method. inspection hook. Read by: tests (test_observer_tab.py)

# studio/widgets/setup_page.py
_.title_text  # method. inspection hook. Read by: tests (test_setup_page.py)
_.laps_text  # method. inspection hook. Read by: tests (test_setup_page.py)
_.warning_text  # method. inspection hook. Read by: tests (test_setup_page.py)
_.message_text  # method. inspection hook. Read by: tests (test_setup_page.py)
_.set_included  # method. inspection hook. Read by: tests (test_setup_page.py)
_.gearing_text  # method. inspection hook. Read by: tests (test_setup_page.py)
_.setup_file  # method. inspection hook. Read by: tests (test_setup_page.py)
_.file_text  # method. inspection hook. Read by: tests (test_setup_page.py)
_.proposal_text  # method. inspection hook. Read by: tests (test_setup_page.py)
_.can_save  # method. inspection hook. Read by: tests (test_setup_page.py)
_.left_for_text  # method. inspection hook. Read by: tests (test_setup_page.py)
_.later_cards  # method. inspection hook. Read by: tests (test_setup_page.py)
_.is_finished  # method. inspection hook. Read by: tests (test_setup_page.py)
_.steps_text  # method. inspection hook. Read by: tests (test_setup_page.py)
_.ask_text  # method. inspection hook. Read by: tests (test_setup_page.py)
_.braking_panel  # method. inspection hook. Read by: tests (test_setup_page.py)

# studio/widgets/track_elevation_dock.py
mesh_reads  # variable. inspection hook. Read by: tests (test_track_docks_rebuilds.py)
_.wait_until_idle  # method. inspection hook. Read by: tests (test_track_docks_rebuilds.py, test_track_elevation_dock.py, ...)
_._envelope_item  # property. inspection hook. Read by: tests (test_track_docks_rebuilds.py, test_track_docks_shutdown.py, ...)
_._strip_item  # property. inspection hook. Read by: tests (test_track_docks_rebuilds.py, test_track_elevation_dock.py)
_._banking_item  # property. inspection hook. Read by: tests (test_track_elevation_dock.py)
_.status_text  # method. inspection hook. Read by: tests (test_track_docks_shutdown.py, test_track_elevation_dock.py)
_.legend_text  # method. inspection hook. Read by: tests (test_track_elevation_dock.py)
_._profile_item  # property. inspection hook. Read by: tests (test_track_docks_rebuilds.py, test_track_elevation_dock.py)
_.corner_ticks  # method. inspection hook. Read by: tests (test_track_elevation_dock.py)
_.mark_lines  # method. inspection hook. Read by: tests (test_track_elevation_dock.py)

# studio/widgets/track_map_dock.py
_.layer_action  # method. inspection hook. Read by: tests (test_track_docks_rebuilds.py, test_track_map_dock.py, ...)
_.layer_problem  # method. inspection hook. Read by: tests (test_track_map_dock.py, test_track_map_layers.py)
_._paint  # attribute. inspection hook. Read by: tests (test_track_map_paint.py)
_._rline_item  # property. inspection hook. Read by: tests (test_track_docks_rebuilds.py, test_track_map_layers.py)
_._knw_item  # property. inspection hook. Read by: tests (test_track_docks_rebuilds.py, test_track_map_knw_overlay.py, ...)
_._overlay_item  # property. inspection hook. Read by: tests (test_track_docks_rebuilds.py, test_track_map_layers.py)
_.picture_cache_bytes  # method. inspection hook. Read by: tests (test_track_docks_rebuilds.py)

# studio/widgets/workbook_tab.py
_.set_at_cursor  # method. inspection hook. Read by: tests (test_bar_panel.py)
_.is_active  # method. inspection hook. Read by: tests (test_channels_dock.py, test_workbook_tab.py)
_.xy_panel  # method. inspection hook. Read by: tests (test_workbook_tab.py, test_xy_panel.py)
_._worksheet_widgets  # property. inspection hook. Read by: tests (_workbook_fixtures.py, test_bar_panel.py, ...)

# studio/worker_gc.py
_.held  # property. inspection hook. Read by: tests (test_captures_dock.py, test_dsp.py, ...); docs (CHANGELOG.md)

# ---------------------------------------------------------------------------
# Used only by lfs_telemetry.experimental (in the repository, not shipped)
# ---------------------------------------------------------------------------

# studio/signals.py
setup_overrides_changed  # variable. used by lfs_telemetry.experimental. Read by: experimental (setup_editor_tab.py)

# telemetry/observables.py
load_car_info_bin_for  # function. used by lfs_telemetry.experimental. Read by: tests (test_car_data.py); experimental (setup_editor_tab.py, setup_tab.py)
import_car_info_bins_from_lfs  # function. used by lfs_telemetry.experimental. Read by: tests (test_lfs_bin_bulk_import.py); experimental (lfs_bin_import.py)

# telemetry/braking.py
best_front_pct  # variable. BrakeSizing (the split of the force with each axle at the peak of its curve; the strength is sized there). Read by: tests (test_braking.py)
