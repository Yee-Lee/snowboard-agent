"""Standby display and button ownership."""

import asyncio
from colorsys import hsv_to_rgb
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from math import ceil, cos, sin, tau
from pathlib import Path
from random import choice

from PIL import Image, ImageDraw, ImageFont

from sbd.core.display import Oled128Renderer, make_display
from sbd.core.gpio import make_gpio

DOUBLE_PRESS_SECONDS = 0.35
POWER_OFF_CONFIRM_SECONDS = 10
POWER_OFF_PROMPT = ("關閉電源？", "短按-取消", "長按-確定")
POWER_OFF_NOTICE = ("Pi 關機中",)
BRIGHT_GREEN = (57, 255, 20)

# Include fluorescent green and sample the other hues every five degrees.
# Full value and a raised minimum channel keep the darker hues visible on black.
CLOCK_COLORS = (BRIGHT_GREEN,) + tuple(
    tuple(round(channel * 255) for channel in hsv_to_rgb(((110 + 5 * step) % 360) / 360, 0.68, 1))
    for step in range(1, 72)
)
ERROR_LABELS = {
    "APP_SPAWN_FAILED": "無法啟動",
    "APP_EXIT_NONZERO": "執行失敗",
    "APP_SIGNALLED": "異常中止",
    "APP_READY_TIMEOUT": "啟動逾時",
    "APP_READY_CHANNEL_FAILED": "啟動通知失敗",
    "APP_STOP_TIMEOUT": "停止逾時",
    "APP_CLEANUP_FAILED": "程序清理失敗",
}


@dataclass(frozen=True)
class AnalogReading:
    hour: int
    minute: int
    second: int


@dataclass(frozen=True)
class ClockReading:
    label: str
    date_label: str
    color: tuple[int, int, int]
    analog: AnalogReading | None


class Standby:
    def __init__(self, display, gpio, button):
        self.display = make_display(display)
        self.gpio = make_gpio(gpio)
        self.button = button
        self.pin = gpio.pins[button.conversation_pin]
        self.management = None
        self.pressed_at = None
        self.short_press_until = None
        self.confirm_poweroff_until = None
        self.clock_hour = None
        self.clock_color = choice(CLOCK_COLORS)
        self.clock_color_pending = False
        self.analog_clock = False
        self.update = None
        self.display_open = False
        self.display_thread = None
        self.gpio_open = False
        self.registered = False
        self.releasing = False
        font = Path(__file__).parents[1] / "core/display/assets/fonts/NotoSansTC-Regular.otf"
        self.font = ImageFont.truetype(str(font), 14)
        medium = str(font.with_name("NotoSansTC-Medium.otf"))
        self.clock_font = ImageFont.truetype(medium, 40)
        self.dial_font = ImageFont.truetype(medium, 48)
        self.date_font = ImageFont.truetype(medium, 11)
        self.poweroff_title_font = ImageFont.truetype(medium, 18)
        self.poweroff_option_font = ImageFont.truetype(medium, 14)

    async def acquire(self):
        self.pressed_at = None
        self.releasing = True
        # The native SSD1351 handle is bound to the thread that opens it.
        self.display_thread = ThreadPoolExecutor(max_workers=1, thread_name_prefix="standby-oled")
        try:
            await self._display_call(asyncio.run, self.display.start())
            self.display_open = True
            await self.gpio.start()
            self.gpio_open = True
            if self.management.state != "ERROR":
                await self.gpio.register_input(
                    self.pin.pin, "both", self._edge, debounce_ms=self.pin.debounce_ms,
                )
                self.registered = True
            initial = self._frame_key()
            await self._display_call(self._draw, initial)
            self.releasing = False
            self.update = asyncio.create_task(self._updates(initial))
        except BaseException:
            await self.release()
            raise

    async def release(self):
        self.pressed_at = None
        self.short_press_until = None
        self.confirm_poweroff_until = None
        self.releasing = True
        failure = None
        if self.update is not None:
            task, self.update = self.update, None
            # Wait for a frame already being transferred before closing SPI.
            try:
                await task
            except Exception as exc:
                failure = exc
        try:
            if self.display_open:
                self.display_open = False
                await self._display_call(asyncio.run, self.display.stop())
        finally:
            if self.display_thread is not None:
                self.display_thread.shutdown(wait=False)
                self.display_thread = None
            try:
                if self.registered:
                    self.registered = False
                    await self.gpio.unregister(self.pin.pin)
            finally:
                if self.gpio_open:
                    self.gpio_open = False
                    await self.gpio.stop()
        if failure is not None:
            raise failure

    async def _display_call(self, operation, *args):
        return await asyncio.get_running_loop().run_in_executor(
            self.display_thread, operation, *args,
        )

    async def _edge(self, event):
        if self.releasing or self.management.state != "IDLE":
            self.pressed_at = None
            return
        now = self.management.clock.now()
        self._expire_button_timers(now)
        press = "falling" if self.pin.active_low else "rising"
        if event.edge == press:
            self.pressed_at = event.at
            return
        pressed, self.pressed_at = self.pressed_at, None
        if pressed is None:
            return
        duration = round((event.at - pressed) * 1000)
        if duration < self.button.short_press_min_ms:
            return
        if self.confirm_poweroff_until is not None:
            self.confirm_poweroff_until = None
            if duration >= self.button.long_press_min_ms:
                self.management.button_poweroff()
            return
        if duration >= self.button.long_press_min_ms:
            self.management.button_start()
        elif self.short_press_until is None:
            self.short_press_until = now + DOUBLE_PRESS_SECONDS
        else:
            self.short_press_until = None
            self.confirm_poweroff_until = now + POWER_OFF_CONFIRM_SECONDS

    def _expire_button_timers(self, now):
        if self.short_press_until is not None and now >= self.short_press_until:
            self.short_press_until = None
            self.analog_clock = not self.analog_clock
        if self.confirm_poweroff_until is not None and now >= self.confirm_poweroff_until:
            self.confirm_poweroff_until = None
            # A press begun on the confirmation screen cannot start the App.
            self.pressed_at = None

    async def show_poweroff(self):
        await self._display_call(self._draw, self._frame_key())

    def app_stopped(self):
        self.clock_color_pending = True

    def _frame_key(self):
        now = datetime.now().astimezone()
        state = self.management.state
        clock = None
        if state == "IDLE" and (self.short_press_until is not None
                                or self.confirm_poweroff_until is not None):
            self._expire_button_timers(self.management.clock.now())
        if state == "RETRY_WAIT":
            lines = (f"重新啟動中 {self.management.retries_used}/2",)
        elif state == "ERROR":
            label = ERROR_LABELS[self.management.last_error.code]
            lines = ("App 已停止", label, "重啟 Pi／SSH 處理")
        elif state == "POWERING_OFF":
            lines = POWER_OFF_NOTICE
        elif self.confirm_poweroff_until is not None and state == "IDLE":
            lines = POWER_OFF_PROMPT
        elif (state == "IDLE" and self.management.poweroff_failure_until is not None
              and self.management.clock.now() < self.management.poweroff_failure_until):
            lines = ("Pi 關機失敗",)
        else:
            hour = (now.date(), now.hour, now.utcoffset())
            if self.clock_color_pending or (self.clock_hour is not None and hour != self.clock_hour):
                self.clock_color = choice([color for color in CLOCK_COLORS if color != self.clock_color])
                self.clock_color_pending = False
            self.clock_hour = hour
            weekday = "一二三四五六日"[now.weekday()]
            date_label = f"週{weekday} {now.day}"
            analog = AnalogReading(now.hour, now.minute, now.second) if self.analog_clock else None
            clock = ClockReading(now.strftime("%H:%M"), date_label, self.clock_color, analog)
            lines = ()
        return now.hour * 60 + now.minute, clock, lines

    async def _updates(self, previous):
        try:
            while not self.releasing:
                await asyncio.sleep(0.25)
                if self.releasing:
                    return
                current = self._frame_key()
                if current != previous:
                    await self._display_call(self._draw, current)
                    previous = current
        except Exception as exc:
            self.management.fatal = exc
            self.management.request_shutdown()
            raise

    def _draw(self, key):
        minute, clock, lines = key
        width, height = self.display.size()
        frame = Image.new("RGB", (width, height))
        draw = ImageDraw.Draw(frame)
        x = width // 2 + (-4, 0, 4)[minute % 3]
        y = height // 2 + (-5, 0, 5)[(minute // 3) % 3]
        if clock is not None and clock.analog is not None:
            mask = self._analog_face(clock.analog)
            frame.paste(clock.color, (x - mask.width // 2, y - mask.height // 2), mask)
        elif clock is not None:
            text = clock.label
            stroke, tracking = 2, 4
            _, top, _, bottom = draw.textbbox(
                (0, 0), text, font=self.clock_font, stroke_width=stroke,
            )
            advances = [self.clock_font.getlength(char) for char in text]
            mask_width = ceil(sum(advances)) + tracking * (len(text) - 1) + 2 * stroke
            mask = Image.new("L", (mask_width, bottom - top))
            glyphs = ImageDraw.Draw(mask)
            offset = stroke
            for char, advance in zip(text, advances, strict=True):
                glyphs.text((offset, -top), char, font=self.clock_font, fill=255,
                            stroke_width=stroke)
                offset += advance + tracking
            clock_width, clock_height = 96, 59
            mask = mask.resize((clock_width, clock_height), Image.Resampling.LANCZOS)
            frame.paste(clock.color, (x - clock_width // 2, y - clock_height // 2), mask)
        elif lines == POWER_OFF_PROMPT:
            title, cancel, confirm = lines
            center_x, center_y = width // 2, height // 2
            draw.text((center_x, center_y - 23), title, fill=(255, 255, 255),
                      font=self.poweroff_title_font, anchor="mm")
            draw.text((center_x, center_y), cancel, fill=BRIGHT_GREEN,
                      font=self.poweroff_option_font, anchor="mm")
            draw.text((center_x, center_y + 23), confirm, fill=(208, 208, 208),
                      font=self.poweroff_option_font, anchor="mm")
        else:
            ink = (255, 255, 255) if lines == POWER_OFF_NOTICE else (104, 104, 104)
            for index, line in enumerate(lines):
                line_y = y + (2 * index - len(lines) + 1) * 10
                draw.text((x, line_y), line, fill=ink, font=self.font, anchor="mm")
        if clock is not None:
            draw.text((width - 1, height - 1), clock.date_label, fill=clock.color,
                      font=self.date_font, anchor="rb")
        self.display.write_pixels(Oled128Renderer._rgb565(frame))
        self.display.show()

    def _analog_face(self, reading):
        size, scale = 112, 3
        center = size * scale // 2
        mask = Image.new("L", (size * scale, size * scale))
        dial = ImageDraw.Draw(mask)

        def point(fraction, radius):
            angle = fraction * tau
            return (round(center + sin(angle) * radius * scale),
                    round(center - cos(angle) * radius * scale))

        rim = 51 * scale
        dial.ellipse(
            (center - rim, center - rim, center + rim, center + rim),
            outline=110, width=scale,
        )
        dial.text(point(0, 44), "12", font=self.dial_font, fill=255, anchor="mm")
        for tick in range(1, 12):
            major = tick % 3 == 0
            inner, width = (40, 3) if major else (44, 2)
            dial.line((point(tick / 12, inner), point(tick / 12, 47)),
                      fill=220, width=width * scale)

        second = reading.second / 60
        dial.line((point(second, -8), point(second, 37)), fill=180, width=2 * scale)
        minute = (reading.minute + second) / 60
        hour = (reading.hour % 12 + minute) / 12
        for fraction, length, width in ((hour, 27, 5), (minute, 36, 3)):
            tip_x, tip_y = point(fraction, length)
            radius = width * scale // 2
            dial.line(((center, center), (tip_x, tip_y)), fill=255, width=width * scale)
            dial.ellipse((tip_x - radius, tip_y - radius, tip_x + radius, tip_y + radius),
                         fill=255)
        hub = 4 * scale
        dial.ellipse((center - hub, center - hub, center + hub, center + hub), fill=255)
        return mask.resize((size, size), Image.Resampling.LANCZOS)
