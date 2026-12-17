# Record a map, save it, restart in localization on it, check the pose and
# reach a Nav2 goal. Expected: pose error a few mm, goal status 4.
start_nav mapping
start_robot
drive
pose_error mapping
map_cmd '{"id":"1","action":"save","name":"hall"}'
sleep 4; map_status | grep -o '"last_result".*'
stop_nav
# Localization starts at the map origin, so the robot must be there.
reset_robot
start_nav localization hall
sleep 10
map_status | grep -oE '"map_id": [^,]*'
pose_error after_load
nav_goal 0.5 0.0
