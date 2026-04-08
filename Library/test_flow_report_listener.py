from __future__ import annotations

from datetime import datetime
import hashlib
from pathlib import Path
import re
import shutil
from typing import Any
import unicodedata

from fpdf import FPDF
from robot.api import logger
from robot.libraries.BuiltIn import BuiltIn


class TestFlowReportListener:
    ROBOT_LISTENER_API_VERSION = 2
    ROBOT_LIBRARY_SCOPE = "GLOBAL"

    def __init__(self) -> None:
        self.ROBOT_LIBRARY_LISTENER = self
        self._tests: list[dict[str, Any]] = []
        self._current_test: dict[str, Any] | None = None
        self._keyword_depth = 0
        self._step_index = 0
        self._saw_keyword_events = False
        self._capture_in_progress = False
        self._last_log_step = ""
        self._run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._output_dir: Path | None = None
        self._artifacts_root: Path | None = None
        self._run_dir: Path | None = None
        self._reports_dir: Path | None = None
        self._screenshots_dir: Path | None = None

    def start_test(self, name: Any, attrs: Any) -> None:
        self._ensure_run_paths()
        self._keyword_depth = 0
        self._step_index = 0
        self._last_log_step = ""
        source = str(self._attr(attrs, "source", "") or "")
        source_name = Path(source).name if source else "unknown.robot"
        self._current_test = {
            "name": str(name or ""),
            "source": source_name,
            "tags": list(self._attr(attrs, "tags", [])),
            "status": "UNKNOWN",
            "message": "",
            "elapsed_ms": 0,
            "screenshots": [],
            "last_shot_hash": "",
        }
        self._capture_step_screenshot(step_name="Test Start")

    def start_keyword(self, name: Any, attrs: Any) -> None:
        self._saw_keyword_events = True
        self._keyword_depth += 1

    def end_keyword(self, name: Any, attrs: Any) -> None:
        kw_type = str(self._attr(attrs, "type", "") or "").upper()
        is_test_body_keyword = not kw_type or kw_type == "KEYWORD"
        if self._current_test and self._keyword_depth == 1 and is_test_body_keyword:
            step_name = str(name or self._attr(attrs, "kwname", "") or self._attr(attrs, "keyword", "") or "Step")
            self._capture_step_screenshot(step_name=step_name)
        self._keyword_depth = max(0, self._keyword_depth - 1)

    def log_message(self, message: Any) -> None:
        # Library listeners on Robot Framework may not receive keyword events.
        # Fallback to log-message driven capture so local runs still get screenshots.
        if self._saw_keyword_events or not self._current_test:
            return

        level = str(getattr(message, "level", "") or "").upper()
        if level not in {"INFO", "WARN", "ERROR"}:
            return

        raw = str(getattr(message, "message", "") or "").strip()
        step_name = self._log_message_to_step(raw)
        if not step_name:
            return
        if step_name == self._last_log_step:
            return

        self._last_log_step = step_name
        self._capture_step_screenshot(step_name=step_name)

    def end_test(self, name: Any, attrs: Any) -> None:
        if not self._current_test:
            return
        self._current_test["status"] = self._attr(attrs, "status", "UNKNOWN")
        self._current_test["message"] = self._attr(attrs, "message", "") or ""
        elapsed_raw = self._attr(attrs, "elapsedtime", 0) or 0
        try:
            self._current_test["elapsed_ms"] = int(str(elapsed_raw))
        except Exception:
            self._current_test["elapsed_ms"] = 0
        self._tests.append(self._current_test)
        self._current_test = None

    def close(self) -> None:
        self._ensure_run_paths()
        assert self._output_dir is not None
        assert self._artifacts_root is not None
        assert self._run_dir is not None
        assert self._reports_dir is not None

        all_report_path = self._reports_dir / "test_report.pdf"
        all_report_path.write_bytes(
            self._render_pdf(self._tests, "Test Report (All Files)", self._run_dir)
        )

        by_source: dict[str, list[dict[str, Any]]] = {}
        for test in self._tests:
            source = str(test.get("source", "unknown.robot"))
            by_source.setdefault(source, []).append(test)

        by_file_dir = self._reports_dir / "by_file"
        by_file_dir.mkdir(parents=True, exist_ok=True)
        for source, tests in by_source.items():
            source_stem = Path(source).stem or "unknown"
            source_slug = self._slugify(source_stem) or "unknown"
            source_report = by_file_dir / f"test_report__{source_slug}.pdf"
            source_report.write_bytes(
                self._render_pdf(tests, f"Test Report ({source})", self._run_dir)
            )

        latest_link = self._artifacts_root / "latest"
        self._refresh_latest_link(latest_link)

        keep_runs_raw = BuiltIn().get_variable_value("${TEST_REPORT_KEEP_RUNS}", 20)
        try:
            keep_runs = max(1, int(str(keep_runs_raw)))
        except Exception:
            keep_runs = 20
        self._cleanup_old_runs(keep_runs=keep_runs)

    def _capture_step_screenshot(self, step_name: str) -> None:
        if not self._current_test:
            return
        if self._capture_in_progress:
            return

        selenium = self._get_selenium_library()
        if selenium is None:
            return

        self._ensure_run_paths()
        assert self._screenshots_dir is not None
        assert self._run_dir is not None

        source_slug = self._path_slug(Path(str(self._current_test.get("source", "unknown.robot"))).stem) or "unknown"
        safe_test = self._path_slug(str(self._current_test.get("name", ""))) or "test"
        screenshot_dir = self._screenshots_dir / source_slug / safe_test
        screenshot_dir.mkdir(parents=True, exist_ok=True)

        self._step_index += 1
        filename = f"{self._step_index:03d}.png"
        file_path = screenshot_dir / filename

        try:
            self._capture_in_progress = True
            selenium.capture_page_screenshot(str(file_path))
        except Exception as err:
            logger.debug(f"TestFlowReportListener: screenshot capture failed for '{file_path}': {err}")
            return
        finally:
            self._capture_in_progress = False

        if not file_path.exists():
            return

        content = file_path.read_bytes()
        shot_hash = hashlib.sha1(content).hexdigest()
        last_hash = str(self._current_test.get("last_shot_hash", ""))
        if last_hash and shot_hash == last_hash:
            file_path.unlink(missing_ok=True)
            return
        self._current_test["last_shot_hash"] = shot_hash

        relative_from_run = file_path.relative_to(self._run_dir).as_posix()
        self._current_test["screenshots"].append({"step": step_name, "path": relative_from_run})

    def _get_selenium_library(self) -> Any | None:
        try:
            return BuiltIn().get_library_instance("SeleniumLibrary")
        except Exception:
            return None

    @staticmethod
    def _attr(source: Any, key: str, default: Any = None) -> Any:
        if source is None:
            return default
        if isinstance(source, dict):
            return source.get(key, default)
        return getattr(source, key, default)

    def _get_output_dir(self) -> Path:
        raw = BuiltIn().get_variable_value("${OUTPUT DIR}", "testresult")
        return Path(str(raw)).resolve()

    def _ensure_run_paths(self) -> None:
        if self._run_dir is not None:
            return
        self._output_dir = self._get_output_dir()
        self._artifacts_root = self._output_dir / "test_artifacts"
        self._run_dir = self._artifacts_root / f"run_{self._run_id}"
        self._reports_dir = self._run_dir / "reports"
        self._screenshots_dir = self._run_dir / "screenshots"
        self._reports_dir.mkdir(parents=True, exist_ok=True)
        self._screenshots_dir.mkdir(parents=True, exist_ok=True)

    def _cleanup_old_runs(self, keep_runs: int) -> None:
        assert self._artifacts_root is not None
        run_dirs = sorted(
            [p for p in self._artifacts_root.glob("run_*") if p.is_dir()],
            key=lambda p: p.name,
            reverse=True,
        )
        for old_dir in run_dirs[keep_runs:]:
            shutil.rmtree(old_dir, ignore_errors=True)

    @staticmethod
    def _slugify(value: str) -> str:
        text = "".join(ch if ch.isalnum() else "_" for ch in value.strip().lower())
        while "__" in text:
            text = text.replace("__", "_")
        return text.strip("_")

    @staticmethod
    def _path_slug(value: str, max_len: int = 72) -> str:
        normalized = unicodedata.normalize("NFKD", value)
        ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", ascii_text.strip().lower()).strip("_")
        if not slug:
            digest = hashlib.sha1(value.encode("utf-8")).hexdigest()[:10]
            slug = f"item_{digest}"
        return slug[:max_len].rstrip("_")

    def _refresh_latest_link(self, latest_link: Path) -> None:
        assert self._run_dir is not None
        try:
            if latest_link.exists() or latest_link.is_symlink():
                if latest_link.is_symlink() or latest_link.is_file():
                    latest_link.unlink()
                else:
                    shutil.rmtree(latest_link, ignore_errors=True)
            latest_link.symlink_to(self._run_dir.name)
            return
        except Exception:
            logger.debug("TestFlowReportListener: symlink for latest artifacts failed, using copy fallback.")

        try:
            if latest_link.exists():
                shutil.rmtree(latest_link, ignore_errors=True)
            shutil.copytree(self._run_dir, latest_link, dirs_exist_ok=True)
        except Exception as err:
            logger.warn(f"TestFlowReportListener: failed to refresh latest artifacts folder: {err}")

    @staticmethod
    def _log_message_to_step(message: str) -> str:
        if not message:
            return ""
        cleaned = re.sub(r"<[^>]+>", " ", message)
        cleaned = " ".join(cleaned.split())
        if not cleaned:
            return ""

        lower = cleaned.lower()
        ignore_fragments = (
            "screenshot saved to",
            "cannot capture screenshot because no browser is open",
            "selenium-screenshot",
            "debug file:",
            "traceback",
            "testflowreportlistener",
        )
        if any(fragment in lower for fragment in ignore_fragments):
            return ""

        if len(cleaned) > 120:
            cleaned = f"{cleaned[:117]}..."
        return cleaned

    def _resolve_logo_path(self) -> Path | None:
        configured = BuiltIn().get_variable_value("${TEST_REPORT_LOGO_PATH}", "")
        candidate = Path(str(configured)).expanduser() if str(configured).strip() else None
        if candidate and candidate.exists():
            return candidate

        bundled_logo = Path(__file__).resolve().parent / "Ayodia-Company-Logo.png"
        if bundled_logo.exists():
            return bundled_logo
        return None

    @staticmethod
    def _first_existing_path(candidates: list[str]) -> str:
        for path in candidates:
            if path and Path(path).exists():
                return path
        return ""

    def _find_unicode_font(self) -> tuple[str, str, str, str]:
        configured_regular = str(BuiltIn().get_variable_value("${TEST_REPORT_FONT_REGULAR}", "") or "").strip()
        configured_bold = str(BuiltIn().get_variable_value("${TEST_REPORT_FONT_BOLD}", "") or "").strip()
        configured_fallback_regular = str(BuiltIn().get_variable_value("${TEST_REPORT_FONT_FALLBACK_REGULAR}", "") or "").strip()
        configured_fallback_bold = str(BuiltIn().get_variable_value("${TEST_REPORT_FONT_FALLBACK_BOLD}", "") or "").strip()

        regular_candidates = [
            configured_regular,
            "/System/Library/Fonts/Supplemental/NotoSansThai-Regular.ttf",  # macOS
            "/usr/share/fonts/truetype/noto/NotoSansThai-Regular.ttf",  # Ubuntu/Debian
            "/usr/share/fonts/noto/NotoSansThai-Regular.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansThai-Regular.ttf",
            "/usr/share/fonts/truetype/thai/Sarabun-Regular.ttf",
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        ]
        bold_candidates = [
            configured_bold,
            "/System/Library/Fonts/Supplemental/NotoSansThai-Bold.ttf",  # macOS
            "/usr/share/fonts/truetype/noto/NotoSansThai-Bold.ttf",  # Ubuntu/Debian
            "/usr/share/fonts/noto/NotoSansThai-Bold.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansThai-Bold.ttf",
            "/usr/share/fonts/truetype/thai/Sarabun-Bold.ttf",
        ]

        fallback_regular_candidates = [
            configured_fallback_regular,
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/opentype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        ]
        fallback_bold_candidates = [
            configured_fallback_bold,
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/opentype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        ]

        regular_font = self._first_existing_path(regular_candidates)
        bold_font = self._first_existing_path(bold_candidates) or regular_font
        fallback_regular = self._first_existing_path(fallback_regular_candidates)
        fallback_bold = self._first_existing_path(fallback_bold_candidates) or fallback_regular

        if regular_font:
            return regular_font, bold_font, fallback_regular, fallback_bold
        raise FileNotFoundError(
            "No Unicode font supporting Thai found. "
            "Please install Arial Unicode, NotoSansThai, or set TEST_REPORT_FONT_* variables."
        )

    def _render_pdf(self, tests: list[dict[str, Any]], title: str, run_dir: Path) -> bytes:  # noqa: C901
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        total = len(tests)
        passed = sum(1 for t in tests if str(t.get("status", "")).upper() == "PASS")
        failed = total - passed

        pdf = FPDF()
        pdf.set_auto_page_break(auto=False)  # manual page control

        regular_font, bold_font, fallback_regular, fallback_bold = self._find_unicode_font()
        pdf.add_font("UniFont", style="", fname=regular_font)
        pdf.add_font("UniFont", style="B", fname=bold_font)
        if fallback_regular:
            pdf.add_font("FallbackFont", style="", fname=fallback_regular)
            pdf.add_font("FallbackFont", style="B", fname=fallback_bold or fallback_regular)
            pdf.set_fallback_fonts(["FallbackFont"])
        logo_path = self._resolve_logo_path()

        # ── Helpers ──────────────────────────────────────────────────
        margin = 12.0
        page_h = 297.0  # A4
        page_w = 210.0
        content_w = page_w - margin * 2

        def new_page() -> None:
            pdf.add_page()
            pdf.set_left_margin(margin)
            pdf.set_right_margin(margin)
            pdf.set_y(margin)

        new_page()

        # ── Header bar ──────────────────────────────────────────────
        hdr_h = 44.0
        pdf.set_fill_color(17, 38, 70)
        pdf.rect(0, 0, page_w, hdr_h, style="F")
        pdf.set_fill_color(58, 120, 210)
        pdf.rect(0, hdr_h - 3, page_w, 3, style="F")
        logo_w = 0.0
        logo_gap = 0.0
        if logo_path is not None:
            logo_w = 26.0
            logo_h = 26.0
            logo_gap = 6.0
            logo_x = page_w - margin - logo_w
            logo_y = 7.0
            pdf.set_fill_color(255, 255, 255)
            pdf.rect(logo_x - 1.5, logo_y - 1.5, logo_w + 3.0, logo_h + 3.0, style="F")
            try:
                pdf.image(str(logo_path), x=logo_x, y=logo_y, w=logo_w, h=logo_h)
            except Exception:
                logo_w = 0.0
                logo_gap = 0.0

        header_text_w = content_w - (logo_w + logo_gap)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("UniFont", "B", 18)
        pdf.set_xy(margin, 9)
        pdf.cell(header_text_w, 11, title)
        pdf.set_font("UniFont", "", 8)
        pdf.set_text_color(170, 194, 226)
        pdf.set_xy(margin, 24)
        pdf.cell(header_text_w, 7, f"Generated: {generated_at}")
        pdf.set_y(hdr_h + 8)

        # ── Summary stat cards ───────────────────────────────────────
        sum_y = pdf.get_y()
        card_gap = 5.0
        card_w = (content_w - card_gap * 2) / 3
        card_h = 26.0
        stats_data = [
            ("Total Tests", str(total), (40, 80, 150), (230, 238, 255), (17, 38, 70)),
            ("Passed", str(passed), (12, 120, 82), (225, 248, 238), (8, 95, 65)),
            ("Failed", str(failed), (180, 48, 48), (255, 234, 234), (145, 35, 35)),
        ]
        for idx, (lbl, val, fg, bg, acc) in enumerate(stats_data):
            cx = margin + idx * (card_w + card_gap)
            pdf.set_fill_color(*bg)
            pdf.rect(cx, sum_y, card_w, card_h, style="F")
            pdf.set_fill_color(*acc)
            pdf.rect(cx, sum_y, 4, card_h, style="F")
            pdf.set_font("UniFont", "B", 19)
            pdf.set_text_color(*fg)
            pdf.set_xy(cx + 9, sum_y + 2)
            pdf.cell(card_w - 11, 13, val)
            pdf.set_font("UniFont", "", 7.5)
            pdf.set_text_color(85, 105, 130)
            pdf.set_xy(cx + 9, sum_y + 16)
            pdf.cell(card_w - 11, 7, lbl)
        pdf.set_y(sum_y + card_h + 10)

        # ── Screenshot layout constants ──────────────────────────────
        # Full-width images, 2 stacked per page
        img_w = content_w
        img_h = round(img_w * 9 / 16)   # 16:9
        cap_h = 8.0
        img_gap = 7.0                     # gap between the 2 stacked images
        label_w = 22.0

        for test in tests:
            name = str(test.get("name", ""))
            source = str(test.get("source", ""))
            status = str(test.get("status", "UNKNOWN"))
            tags = test.get("tags", [])
            message = str(test.get("message", ""))
            elapsed = int(test.get("elapsed_ms", 0))
            elapsed_s = f"{elapsed / 1000:.2f}s"
            is_pass = status.upper() == "PASS"
            status_fg = (12, 120, 82) if is_pass else (180, 48, 48)
            status_bg = (225, 248, 238) if is_pass else (255, 234, 234)
            accent_rgb = (8, 95, 65) if is_pass else (145, 35, 35)

            # Page break if not enough room for info section (~50mm)
            if pdf.get_y() > page_h - margin - 50:
                new_page()

            # ── Colored top stripe per test ───────────────────────────
            stripe_y = pdf.get_y()
            pdf.set_fill_color(*accent_rgb)
            pdf.rect(margin, stripe_y, content_w, 2, style="F")
            pdf.set_y(stripe_y + 5)

            # ── Test name ────────────────────────────────────────────
            pdf.set_font("UniFont", "B", 11.5)
            pdf.set_text_color(17, 38, 70)
            pdf.set_x(margin)
            pdf.multi_cell(content_w, 7.0, name, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)

            # ── Info rows ────────────────────────────────────────────
            pdf.set_font("UniFont", "", 8.5)

            pdf.set_x(margin)
            pdf.set_text_color(110, 130, 155)
            pdf.cell(label_w, 5.5, "File:", new_x="RIGHT", new_y="LAST")
            pdf.set_text_color(30, 50, 75)
            pdf.cell(content_w - label_w, 5.5, source, new_x="LMARGIN", new_y="NEXT")

            pdf.set_x(margin)
            pdf.set_text_color(110, 130, 155)
            pdf.cell(label_w, 5.5, "Result:", new_x="RIGHT", new_y="LAST")
            pdf.set_fill_color(*status_bg)
            pdf.set_text_color(*status_fg)
            pdf.set_font("UniFont", "B", 8.5)
            pdf.cell(24, 5.5, f"  {status}  ", fill=True, new_x="RIGHT", new_y="LAST")
            pdf.set_font("UniFont", "", 8.5)
            pdf.set_text_color(110, 130, 155)
            pdf.cell(content_w - label_w - 24, 5.5, f"  {elapsed_s}", new_x="LMARGIN", new_y="NEXT")

            if tags:
                pdf.set_x(margin)
                pdf.set_text_color(110, 130, 155)
                pdf.cell(label_w, 5.5, "Tags:", new_x="RIGHT", new_y="LAST")
                pdf.set_text_color(30, 50, 75)
                pdf.multi_cell(content_w - label_w, 5.5, ", ".join(str(t) for t in tags), new_x="LMARGIN", new_y="NEXT")

            if message:
                pdf.set_x(margin)
                pdf.set_text_color(110, 130, 155)
                pdf.cell(label_w, 5.5, "Msg:", new_x="RIGHT", new_y="LAST")
                pdf.set_text_color(180, 48, 48)
                pdf.multi_cell(content_w - label_w, 5.5, message, new_x="LMARGIN", new_y="NEXT")

            pdf.ln(6)

            # ── Screenshots ──────────────────────────────────────────
            shots = test.get("screenshots", [])
            shot_count = len(shots)

            pdf.set_font("UniFont", "B", 7.5)
            pdf.set_text_color(58, 120, 210)
            pdf.set_x(margin)
            pdf.cell(content_w, 5, f"FLOW SCREENSHOTS  \u2022  {shot_count} step{'s' if shot_count != 1 else ''}", new_x="LMARGIN", new_y="NEXT")
            pdf.set_draw_color(58, 120, 210)
            pdf.set_line_width(0.3)
            pdf.line(margin, pdf.get_y(), margin + content_w, pdf.get_y())
            pdf.set_line_width(0.2)
            pdf.ln(4)

            if shots:
                i = 0
                while i < len(shots):
                    # Each pair of 2 screenshots gets its own page
                    if i == 0:
                        # First pair: check if fits after info section
                        n = min(2, len(shots))
                        needed = n * (img_h + cap_h + 4) + (n - 1) * img_gap
                        if pdf.get_y() + needed > page_h - margin:
                            new_page()
                    else:
                        new_page()

                    for slot in range(2):
                        if i + slot >= len(shots):
                            break
                        shot = shots[i + slot]
                        step = str(shot.get("step", ""))
                        img_path = run_dir / str(shot.get("path", ""))
                        index = i + slot + 1
                        y0 = pdf.get_y()

                        # Image placeholder + border
                        pdf.set_fill_color(238, 242, 250)
                        pdf.set_draw_color(195, 210, 230)
                        pdf.rect(margin, y0, img_w, img_h, style="FD")

                        if img_path.exists():
                            try:
                                pdf.image(str(img_path), x=margin, y=y0, w=img_w, h=img_h)
                                pdf.set_draw_color(195, 210, 230)
                                pdf.rect(margin, y0, img_w, img_h, style="D")
                            except Exception:
                                pass

                        # Step number badge (top-left of image)
                        b_w, b_h = 20.0, 7.0
                        pdf.set_fill_color(17, 38, 70)
                        pdf.rect(margin + 4, y0 + 4, b_w, b_h, style="F")
                        pdf.set_font("UniFont", "B", 6.5)
                        pdf.set_text_color(255, 255, 255)
                        pdf.set_xy(margin + 4, y0 + 4)
                        pdf.cell(b_w, b_h, f"Step {index}", align="C")

                        # Caption (strip library prefix)
                        cap = step.split(".", 1)[1].strip() if "." in step else step
                        pdf.set_xy(margin, y0 + img_h + 1)
                        pdf.set_font("UniFont", "", 8)
                        pdf.set_text_color(40, 60, 90)
                        pdf.cell(img_w, cap_h - 1, cap, align="C", new_x="LMARGIN", new_y="NEXT")

                        if slot == 0 and (i + 1) < len(shots):
                            pdf.ln(img_gap)

                    i += 2

            else:
                pdf.set_font("UniFont", "", 8.5)
                pdf.set_text_color(160, 175, 195)
                pdf.set_x(margin)
                pdf.cell(content_w, 7, "No screenshots captured.", new_x="LMARGIN", new_y="NEXT")

            pdf.ln(6)
            pdf.set_draw_color(210, 222, 238)
            pdf.set_x(margin)
            pdf.line(margin, pdf.get_y(), margin + content_w, pdf.get_y())
            pdf.ln(8)

        return bytes(pdf.output())

    @staticmethod
    def _safe_filename_stem(value: str) -> str:
        text = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in value.strip())
        while "__" in text:
            text = text.replace("__", "_")
        return text.strip("_") or "unknown"


_LISTENER = TestFlowReportListener()
ROBOT_LIBRARY_LISTENER = _LISTENER
ROBOT_LISTENER_API_VERSION = 2
