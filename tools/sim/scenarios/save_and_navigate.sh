# "Save & navigate": save while mapping, restart in localization without
# moving the robot. map_manager hands the position over; needs a bringup with
# that feature (run with --bringup). Expected: after_switch error a few mm.
start_nav mapping
start_robot
drive
pose_error mapping
map_cmd '{"id":"1","action":"save","name":"hall","navigate":true}'
sleep 4; map_status | grep -o '"last_result".*'
stop_nav
start_nav localization hall
sleep 20
map_status | grep -oE '"map_id": [^,]*|"locating": [a-z]*' | tr '\n' ' '; echo
pose_error after_switch
nav_goal 0.5 0.0
