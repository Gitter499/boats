#!/bin/sh
# Re-vendor the RoboCommand protobuf bindings: update.sh <robocommand checkout>
set -e
src=$1; here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$here/roboboat2026" "$here/robotx2026"
cp "$src/LICENSE" "$here/LICENSE"
cp "$src/RoboBoat_2026/msgs/report_pb2.py" "$here/roboboat2026/"
cp "$src/RobotX_2026/gen/python/common_pb2.py" "$src"/RobotX_2026/gen/python/robotx/*_pb2.py "$here/robotx2026/"
# The only change: absolute imports become package-relative.
sed -i -e 's/^import common_pb2/from . import common_pb2/' -e 's/^from robotx import/from . import/' "$here"/robotx2026/*_pb2.py
touch "$here/__init__.py" "$here/../__init__.py" "$here/roboboat2026/__init__.py" "$here/robotx2026/__init__.py"
echo "vendored from $(git -C "$src" remote get-url origin) @ $(git -C "$src" rev-parse HEAD)" > "$here/SOURCE"
