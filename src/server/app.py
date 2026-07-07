import traceback
from flask import Flask, request, jsonify
from common.region import extract_region
from detection import state
from .recommend import recommend_slots
from .navigation import plan_path
from .map_builder import build_map


def create_app() -> Flask:
    app = Flask(__name__)

    @app.route("/api/parking/summary", methods=["GET"])
    def get_summary():
        video_name = request.args.get("video")
        result = state.get_summary()
        if video_name:
            result["video"] = video_name
        return jsonify(result)

    @app.route("/api/parking/regions", methods=["GET"])
    def get_regions():
        s = state.get_state()
        slots = s["slots"]
        status = s["slot_status"]
        region_slots: dict = {}
        for slot in slots:
            sid = slot.get("slot_id", "")
            region = extract_region(sid)
            region_slots.setdefault(region, []).append(sid)
        regions_data = []
        for region_name, slot_ids in region_slots.items():
            occupied = sum(1 for sid in slot_ids if status.get(sid, 0))
            free = len(slot_ids) - occupied
            free_slots_list = [sid for sid in slot_ids if not status.get(sid, 0)]
            regions_data.append({
                "region": region_name, "total": len(slot_ids),
                "occupied": occupied, "free": free, "free_slots": free_slots_list,
            })
        return jsonify({"regions": regions_data})

    @app.route("/api/parking/map", methods=["GET"])
    def get_map():
        try:
            video_name = request.args.get("video")
            return jsonify(build_map(video_name=video_name))
        except Exception as e:
            traceback.print_exc()
            return jsonify({"error": str(e)}), 500

    @app.route("/api/parking/recommend", methods=["GET"])
    def api_parking_recommend():
        try:
            car_x = int(request.args.get("car_x", 960))
            car_y = int(request.args.get("car_y", 1080))
        except (ValueError, TypeError):
            car_x, car_y = 960, 1080
        target_region = request.args.get("region")
        try:
            video_name = request.args.get("video")
            recs = recommend_slots(
                car_position=(car_x, car_y),
                slot_status=state.get_state()["slot_status"],
                target_region=target_region,
                video_name=video_name,
            )
            recommended = recs.get("recommended_slots", {})
            if target_region:
                return jsonify(recommended.get(target_region, []))
            return jsonify(recommended)
        except Exception as e:
            traceback.print_exc()
            return jsonify({"error": str(e)}), 500

    @app.route("/api/parking/navigation", methods=["GET"])
    def navigation():
        slot_id = request.args.get("slot_id")
        mode = request.args.get("mode", "astar")
        if not slot_id:
            return jsonify({"code": 400, "msg": "missing slot_id"}), 400
        try:
            video_name = request.args.get("video")
            result, err = plan_path(slot_id, mode, video_name=video_name)
            if err:
                return jsonify({"code": 400, "msg": err}), 400
            return jsonify({"code": 200, "data": result})
        except Exception as e:
            traceback.print_exc()
            return jsonify({"code": 500, "msg": str(e)}), 500

    @app.route("/api/parking/slots", methods=["GET"])
    def get_slots():
        try:
            target_region = request.args.get("region")
            s = state.get_state()
            slots = s["slots"]
            status = s["slot_status"]
            result = []
            for slot in slots:
                sid = slot.get("slot_id")
                if not sid: continue
                region = extract_region(sid)
                if target_region and region != target_region: continue
                polygon = slot.get("polygon", [])
                occupied = bool(status.get(sid, 0))
                cx = sum(p[0] for p in polygon) / len(polygon) if polygon else 0
                cy = sum(p[1] for p in polygon) / len(polygon) if polygon else 0
                result.append({
                    "slot_id": sid, "region": region, "polygon": polygon,
                    "center": {"x": cx, "y": cy}, "occupied": occupied,
                })
            return jsonify({"code": 200, "total": len(result), "slots": result})
        except Exception as e:
            traceback.print_exc()
            return jsonify({"code": 500, "error": str(e)}), 500

    return app
