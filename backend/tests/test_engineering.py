from __future__ import annotations

import asyncio
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402
import httpx  # noqa: E402
from PIL import Image  # noqa: E402

import main  # noqa: E402
from matcher import build_plans, load_catalog  # noqa: E402
from models import StylePlan, StyleProfile, normalize_profile, parse_llm_json  # noqa: E402
from storage import JobStore  # noqa: E402


def make_image_bytes(width: int = 240, height: int = 300, orientation: int | None = None) -> bytes:
    img = Image.new("RGB", (width, height), color=(180, 175, 165))
    buf = io.BytesIO()
    if orientation is not None:
        exif = img.getexif()
        exif[274] = orientation  # 274 = Orientation tag
        img.save(buf, format="JPEG", exif=exif.tobytes())
    else:
        img.save(buf, format="JPEG")
    return buf.getvalue()


class ModelsAndSchemaTests(unittest.TestCase):
    def test_parse_llm_json_strips_fences_and_extra_text(self) -> None:
        raw = "Here is the result:\n```json\n{\"face\": {\"shape\": \"oval\"}}\n```\nDone."
        parsed = parse_llm_json(raw)
        self.assertEqual(parsed["face"]["shape"], "oval")

    def test_normalize_profile_coerces_invalid_enums_and_clamps_confidence(self) -> None:
        messy = {
            "face": {"shape": "diamond", "jaw_presence": "super_sharp", "cheekbone_presence": "HIGH"},
            "features": {
                "visual_weight": "heavy",
                "contrast": "medium-high",
                "softness": "invalid_val",
                "brow_presence": "low",
                "eye_presence": "STRONG",
            },
            "hair": {"density": "high", "texture": "slight-wave", "length": "tiny", "current_style": "微分碎盖"},
            "photo_quality": {"lighting": "自然光", "angle": "frontal", "confidence": 1.8},
            "limitations": ["光线略偏暖", "", "  半身照  "],
        }
        prof = normalize_profile(messy)
        self.assertIsInstance(prof, StyleProfile)
        self.assertEqual(prof.face.shape, "heart")
        self.assertEqual(prof.face.jaw_presence, "unknown")
        self.assertEqual(prof.face.cheekbone_presence, "strong")
        self.assertEqual(prof.features.visual_weight, "high")
        self.assertEqual(prof.features.contrast, "high")
        self.assertEqual(prof.features.softness, "unknown")
        self.assertEqual(prof.features.brow_presence, "subtle")
        self.assertEqual(prof.hair.texture, "straight_slight_wave")
        self.assertEqual(prof.hair.length, "unknown")
        self.assertEqual(prof.photo_quality.angle, "front")
        self.assertEqual(prof.photo_quality.confidence, 1.0)
        self.assertEqual(prof.limitations, ["光线略偏暖", "半身照"])


class DynamicMatcherTests(unittest.TestCase):
    def test_catalog_loads_all_eight_directions(self) -> None:
        catalog = load_catalog()
        self.assertEqual(len(catalog), 8)

    def test_plans_respond_dynamically_to_profile_goal_and_strength(self) -> None:
        soft_profile = normalize_profile(
            {
                "face": {"shape": "round", "jaw_presence": "soft", "cheekbone_presence": "soft"},
                "features": {
                    "visual_weight": "low",
                    "contrast": "low",
                    "softness": "high",
                    "brow_presence": "subtle",
                    "eye_presence": "medium",
                },
                "hair": {"density": "medium", "texture": "wavy", "length": "short", "current_style": "短碎发"},
                "photo_quality": {"lighting": "柔和室内光", "angle": "front", "confidence": 0.85},
                "limitations": [],
            }
        )
        sharp_profile = normalize_profile(
            {
                "face": {"shape": "square", "jaw_presence": "strong", "cheekbone_presence": "strong"},
                "features": {
                    "visual_weight": "high",
                    "contrast": "high",
                    "softness": "low",
                    "brow_presence": "strong",
                    "eye_presence": "strong",
                },
                "hair": {"density": "high", "texture": "straight", "length": "long", "current_style": "中长发"},
                "photo_quality": {"lighting": "自然光", "angle": "front", "confidence": 0.60},
                "limitations": ["侧光阴影"],
            }
        )

        plans_soft_clean = build_plans(soft_profile, goal="更清爽", strength=1)
        plans_sharp_mature = build_plans(sharp_profile, goal="更成熟", strength=5)

        self.assertEqual(len(plans_soft_clean), 4)
        self.assertEqual(len(plans_sharp_mature), 4)

        # Positions are distinct and ordered
        expected_positions = ["most_suitable", "more_mature", "softer_relaxed", "exploration"]
        self.assertEqual([p["position"] for p in plans_soft_clean], expected_positions)
        self.assertEqual([p["position"] for p in plans_sharp_mature], expected_positions)

        # 4 distinct style_ids within each recommendation set
        self.assertEqual(len({p["style_id"] for p in plans_soft_clean}), 4)
        self.assertEqual(len({p["style_id"] for p in plans_sharp_mature}), 4)

        # Primary recommendation differs between soft+clean vs sharp+mature
        self.assertNotEqual(plans_soft_clean[0]["style_id"], plans_sharp_mature[0]["style_id"])

        # Low confidence adds conservative note in reason
        self.assertIn("保守微调", plans_sharp_mature[0]["reason"])

        # Validate every plan strictly via StylePlan Pydantic schema
        for plan in plans_soft_clean + plans_sharp_mature:
            validated = StylePlan(**plan)
            self.assertGreaterEqual(len(validated.keywords), 2)

        # Component selection changes with strength on the same profile & goal
        low_strength = build_plans(sharp_profile, goal="更有氛围", strength=1)
        high_strength = build_plans(sharp_profile, goal="更有氛围", strength=5)
        low_comps = {p["style_id"]: p["components"] for p in low_strength}
        high_comps = {p["style_id"]: p["components"] for p in high_strength}
        shared_ids = set(low_comps) & set(high_comps)
        self.assertTrue(shared_ids)
        self.assertTrue(any(low_comps[sid] != high_comps[sid] for sid in shared_ids))


class StorageTests(unittest.TestCase):
    def test_atomic_write_delete_and_retention_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            store = JobStore(Path(tmpdir))
            valid_id = "a" * 32
            expired_id = "b" * 32

            # Reject path traversal
            with self.assertRaises(Exception):
                store.read_job("../../etc/passwd")

            gen_img = store.upload_path("generated_test.png")
            gen_img.write_bytes(b"png")
            orig_img = store.upload_path(f"{valid_id}.jpg")
            orig_img.write_bytes(b"jpg")

            store.write_job(
                valid_id,
                {
                    "id": valid_id,
                    "status": "completed",
                    "plans": [{"image_url": "/files/uploads/generated_test.png"}],
                },
            )
            self.assertEqual(list(store.results_dir.glob(".*.tmp")), [])
            self.assertEqual(store.read_job(valid_id)["status"], "completed")

            # Delete job cleans up json + uploaded photo + generated image
            self.assertTrue(store.delete_job(valid_id))
            self.assertFalse(gen_img.exists())
            self.assertFalse(orig_img.exists())

            # Retention cleanup removes expired jobs & orphan uploads
            exp_img = store.upload_path(f"{expired_id}.jpg")
            exp_img.write_bytes(b"old")
            store.write_job(expired_id, {"id": expired_id, "status": "completed"})
            old_ts = time.time() - 7200
            os.utime(store.job_path(expired_id), (old_ts, old_ts))
            os.utime(exp_img, (old_ts, old_ts))

            removed = store.cleanup_expired(retention_hours=1.0)
            self.assertGreaterEqual(removed, 1)
            self.assertFalse(store.job_path(expired_id).exists())
            self.assertFalse(exp_img.exists())


class ApiEndToEndTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.isolated_store = JobStore(Path(self.tmpdir.name))
        self.orig_store = main.store
        main.store = self.isolated_store
        # Re-point static mount directory for test isolation
        for route in main.app.routes:
            if getattr(route, "name", None) == "uploads":
                route.app.directory = str(self.isolated_store.uploads_dir)

    def tearDown(self) -> None:
        main.store = self.orig_store
        self.tmpdir.cleanup()

    def test_sanitize_error_redacts_secrets_and_urls(self) -> None:
        err = RuntimeError("Failed calling https://internal.proxy.example/v1/images with Bearer sk-secret123456789")
        cleaned = main.sanitize_error(err)
        self.assertNotIn("internal.proxy.example", cleaned)
        self.assertNotIn("sk-secret123456789", cleaned)
        self.assertIn("[UPSTREAM_URL]", cleaned)
        self.assertIn("[REDACTED]", cleaned)

    def test_full_job_flow_exif_transpose_security_and_delete(self) -> None:
        env_overrides = {
            "STYLE_AI_MOCK_VISION": "true",
            "STYLE_AI_ENABLE_IMAGE_GEN": "false",
            "STYLE_AI_MAX_IMAGE_MB": "1",
        }
        with patch.dict(os.environ, env_overrides, clear=False):
            with TestClient(main.app) as client:
                health = client.get("/api/health").json()
                self.assertTrue(health["ok"])
                self.assertTrue(health["configured"])
                self.assertFalse(health["image_generation_enabled"])

                # Invalid job_id rejected with 400
                self.assertEqual(client.get("/api/jobs/not-a-valid-id").status_code, 400)

                # Tiny image rejected with 422
                tiny = make_image_bytes(32, 32)
                res_tiny = client.post(
                    "/api/jobs",
                    files={"photo": ("tiny.jpg", tiny, "image/jpeg")},
                    data={"goal": "更清爽", "strength": "3"},
                )
                self.assertEqual(res_tiny.status_code, 422)

                # Out-of-range strength rejected with 422
                valid_bytes = make_image_bytes(120, 200, orientation=6)  # Rotated 90 CW in EXIF
                res_bad_strength = client.post(
                    "/api/jobs",
                    files={"photo": ("selfie.jpg", valid_bytes, "image/jpeg")},
                    data={"goal": "更清爽", "strength": "9"},
                )
                self.assertEqual(res_bad_strength.status_code, 422)

                # Create job with EXIF-rotated portrait image
                res_create = client.post(
                    "/api/jobs",
                    files={"photo": ("selfie.jpg", valid_bytes, "image/jpeg")},
                    data={"goal": "更清爽", "strength": "4"},
                )
                self.assertEqual(res_create.status_code, 200)
                job_id = res_create.json()["job_id"]

                # Verify EXIF orientation was transposed (120x200 w/ Orientation 6 -> 200x120)
                saved_img_path = self.isolated_store.upload_path(f"{job_id}.jpg")
                with Image.open(saved_img_path) as saved_img:
                    self.assertEqual(saved_img.size, (200, 120))

                # Wait briefly for mock vision pipeline to finish
                deadline = time.time() + 5.0
                status_payload = {}
                while time.time() < deadline:
                    status_payload = client.get(f"/api/jobs/{job_id}").json()
                    if status_payload.get("status") in ("completed", "failed"):
                        break
                    time.sleep(0.08)

                self.assertEqual(status_payload.get("status"), "completed")

                # Verify /files/results/{job_id}.json is NOT publicly exposed via StaticFiles
                leak_res = client.get(f"/files/results/{job_id}.json")
                self.assertNotEqual(leak_res.status_code, 200)
                if leak_res.status_code == 200:
                    self.fail("Result JSON should not be served by static mount")

                # Fetch final result
                result_res = client.get(f"/api/results/{job_id}")
                self.assertEqual(result_res.status_code, 200)
                result_data = result_res.json()
                self.assertEqual(len(result_data["plans"]), 4)
                for plan in result_data["plans"]:
                    self.assertIsNone(plan["image_url"])
                    self.assertNotIn("image_note", plan)

                # Delete job cleans up everything
                del_res = client.delete(f"/api/jobs/{job_id}")
                self.assertEqual(del_res.status_code, 200)
                self.assertEqual(client.get(f"/api/jobs/{job_id}").status_code, 404)
                self.assertFalse(saved_img_path.exists())

    def test_cancel_in_flight_job(self) -> None:
        async def slow_vision(*_args, **_kwargs):
            await asyncio.sleep(5.0)
            return {}

        env_overrides = {"STYLE_AI_MOCK_VISION": "true"}
        with patch.dict(os.environ, env_overrides, clear=False), patch.object(main, "call_vision", side_effect=slow_vision):
            with TestClient(main.app) as client:
                img_bytes = make_image_bytes(160, 160)
                create_res = client.post(
                    "/api/jobs",
                    files={"photo": ("face.jpg", img_bytes, "image/jpeg")},
                    data={"goal": "更成熟", "strength": "3"},
                )
                job_id = create_res.json()["job_id"]
                cancel_res = client.post(f"/api/jobs/{job_id}/cancel")
                self.assertEqual(cancel_res.status_code, 200)
                status_res = client.get(f"/api/jobs/{job_id}").json()
                self.assertEqual(status_res["status"], "cancelled")


if __name__ == "__main__":
    unittest.main()
