class ConfigError(RuntimeError): ...
class ConfigFileError(ConfigError): ...
class ConfigParseError(ConfigError): ...
class UnknownConfigKey(ConfigError): ...
class ConfigTypeError(ConfigError): ...
class ConfigValueError(ConfigError): ...
class MissingSecretError(ConfigError): ...


def _validate_mqtt(config: 'AppConfig') -> None:
    import ipaddress
    import math
    import re

    external = config.external_message
    if type(external.buffer_max) is not int or external.buffer_max < 1:
        raise ConfigValueError("external_message.buffer_max must be positive")
    if external.overflow_policy not in {"drop_oldest", "drop_newest", "reject"}:
        raise ConfigValueError("external_message.overflow_policy invalid")
    mqtt = config.adaptors.mqtt
    if mqtt.provider not in {"local_test", "external"}:
        raise ConfigValueError("adaptors.mqtt.provider invalid")
    if type(mqtt.host) is not str or not mqtt.host.strip():
        raise ConfigValueError("adaptors.mqtt.host invalid")
    if type(mqtt.port) is not int or not 1 <= mqtt.port <= 65535:
        raise ConfigValueError("adaptors.mqtt.port invalid")
    namespace = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}\Z")
    identifier = re.compile(r"[A-Za-z0-9._:-]{1,64}\Z")
    for field in ("topic_prefix", "device_id"):
        if type(getattr(mqtt, field)) is not str or not namespace.fullmatch(getattr(mqtt, field)):
            raise ConfigValueError(f"adaptors.mqtt.{field} invalid")
    if type(mqtt.client_id) is not str or not identifier.fullmatch(mqtt.client_id):
        raise ConfigValueError("adaptors.mqtt.client_id invalid")
    for field, expected in (
        ("command_topic_suffix", "commands/remote-connection"),
        ("result_topic_suffix", "results/remote-connection"),
        ("notification_topic_suffix", "notifications"),
    ):
        if getattr(mqtt, field) != expected:
            raise ConfigValueError(f"adaptors.mqtt.{field} is fixed by wire v1")
    if type(mqtt.qos) is not int or mqtt.qos != 1:
        raise ConfigValueError("adaptors.mqtt.qos must be 1")
    if (type(mqtt.send_timeout_seconds) not in (int, float) or
            not math.isfinite(mqtt.send_timeout_seconds) or mqtt.send_timeout_seconds <= 0):
        raise ConfigValueError("adaptors.mqtt.send_timeout_seconds invalid")
    if type(mqtt.keepalive_seconds) is not int or not 5 <= mqtt.keepalive_seconds <= 600:
        raise ConfigValueError("adaptors.mqtt.keepalive_seconds invalid")
    if type(mqtt.tls_enabled) is not bool or type(mqtt.verify_server) is not bool:
        raise ConfigValueError("adaptors.mqtt TLS policy invalid")
    if not mqtt.tls_enabled and mqtt.ca_path is not None:
        raise ConfigValueError("adaptors.mqtt.ca_path requires TLS")
    if mqtt.policy.enabled and (
        config.cognition.llm.profile_id != "core-m5-tool-001" or
        not config.perception.read.enabled or
        not config.input_sources.external_message.policy.enabled or
        "mqtt" not in external.allowed_channels
    ):
        raise ConfigValueError("M5 MQTT capability combination is invalid")
    if mqtt.provider == "external" and mqtt.policy.enabled:
        try:
            loopback = mqtt.host.lower() == "localhost" or ipaddress.ip_address(mqtt.host).is_loopback
        except ValueError:
            loopback = mqtt.host.lower() == "localhost"
        if loopback or not mqtt.tls_enabled or not mqtt.verify_server:
            raise ConfigValueError("external MQTT requires remote verified TLS")
        if mqtt.ca_path is None or not mqtt.ca_path.is_file():
            raise ConfigValueError("external MQTT requires an existing CA file")
        if type(mqtt.username) is not str or not mqtt.username.strip():
            raise ConfigValueError("external MQTT requires username")
        if mqtt.password is None:
            raise MissingSecretError("external MQTT requires SBD_MQTT_PASSWORD")
        if not mqtt.password.reveal():
            raise ConfigValueError("external MQTT password must be non-empty")

def validate_config(config: 'AppConfig'):
    # required=True + enabled=False => ConfigValueError
    def check_policy(p, path):
        if p.required and not p.enabled:
            raise ConfigValueError(f"{path}: required=True but enabled=False is a contradiction")

    check_policy(config.perception.listen, "perception.listen")
    check_policy(config.perception.read, "perception.read")
    check_policy(config.perception.look, "perception.look")
    check_policy(config.action.speak, "action.speak")
    check_policy(config.action.tool, "action.tool")
    check_policy(config.action.rest, "action.rest")
    check_policy(config.input_sources.button.policy, "input_sources.button.policy")
    check_policy(config.input_sources.voice_wake.policy, "input_sources.voice_wake.policy")
    check_policy(config.input_sources.external_message.policy, "input_sources.external_message.policy")
    check_policy(config.adaptors.mqtt.policy, "adaptors.mqtt.policy")

    _validate_mqtt(config)

    # default_perceptions non-empty tuple of valid kinds
    if not config.perception.default_perceptions:
        raise ConfigValueError("perception.default_perceptions cannot be empty")

    seen = set()
    for kind in config.perception.default_perceptions:
        if kind not in {"listen", "read", "look"}:
            raise ConfigValueError(f"Unknown default perception kind: {kind}")
        if kind in seen:
            raise ConfigValueError(f"Duplicate default perception kind: {kind}")
        seen.add(kind)

    # validate timeouts > 0, finite
    import math
    def check_timeout(val, path):
        if type(val) not in (int, float):
            raise ConfigTypeError(f"{path} must be a number, got {type(val)}")
        if math.isnan(val) or math.isinf(val) or val <= 0:
            raise ConfigValueError(f"{path} timeout must be a finite positive number, got {val}")

    check_timeout(config.wake.ack_seconds, "wake.ack_seconds")
    check_timeout(config.perception.timeout_seconds.listen, "perception.timeout_seconds.listen")
    check_timeout(config.perception.timeout_seconds.read, "perception.timeout_seconds.read")
    check_timeout(config.perception.timeout_seconds.look, "perception.timeout_seconds.look")
    check_timeout(config.cognition.reason_timeout_seconds, "cognition.reason_timeout_seconds")
    check_timeout(config.cognition.llm.child_ready_timeout_seconds, "cognition.llm.child_ready_timeout_seconds")
    check_timeout(config.cognition.llm.generation_timeout_seconds, "cognition.llm.generation_timeout_seconds")
    check_timeout(config.cognition.llm.terminal_grace_seconds, "cognition.llm.terminal_grace_seconds")
    check_timeout(config.cognition.llm.child_terminate_timeout_seconds, "cognition.llm.child_terminate_timeout_seconds")
    check_timeout(config.cognition.llm.child_kill_wait_timeout_seconds, "cognition.llm.child_kill_wait_timeout_seconds")
    for name, value in (
        ("perception.listen.adapter.child_ready_timeout_seconds", config.perception.listen.adapter.child_ready_timeout_seconds),
        ("perception.listen.adapter.child_terminate_timeout_seconds", config.perception.listen.adapter.child_terminate_timeout_seconds),
        ("perception.listen.adapter.child_kill_wait_timeout_seconds", config.perception.listen.adapter.child_kill_wait_timeout_seconds),
        ("action.tts.child_ready_timeout_seconds", config.action.tts.child_ready_timeout_seconds),
        ("action.tts.child_terminate_timeout_seconds", config.action.tts.child_terminate_timeout_seconds),
        ("action.tts.child_kill_wait_timeout_seconds", config.action.tts.child_kill_wait_timeout_seconds),
        ("perception.look.adapter.child_terminate_timeout_seconds", config.perception.look.adapter.child_terminate_timeout_seconds),
        ("perception.look.adapter.child_kill_wait_timeout_seconds", config.perception.look.adapter.child_kill_wait_timeout_seconds),
    ):
        check_timeout(value, name)

    # Cancel timeouts
    check_timeout(config.cancel.abort_timeout_seconds.default, "cancel.abort_timeout_seconds.default")
    for k, v in config.cancel.abort_timeout_seconds.by_kind.items():
        check_timeout(v, f"cancel.abort_timeout_seconds.by_kind.{k}")
    check_timeout(config.cancel.force_abort_timeout_seconds.default, "cancel.force_abort_timeout_seconds.default")
    for k, v in config.cancel.force_abort_timeout_seconds.by_kind.items():
        check_timeout(v, f"cancel.force_abort_timeout_seconds.by_kind.{k}")

    # Resource timeouts
    check_timeout(config.resource.startup_timeout_seconds.default, "resource.startup_timeout_seconds.default")
    for k, v in config.resource.startup_timeout_seconds.by_kind.items():
        check_timeout(v, f"resource.startup_timeout_seconds.by_kind.{k}")
    check_timeout(config.resource.stop_timeout_seconds.default, "resource.stop_timeout_seconds.default")
    for k, v in config.resource.stop_timeout_seconds.by_kind.items():
        check_timeout(v, f"resource.stop_timeout_seconds.by_kind.{k}")
    check_timeout(config.resource.recovery_timeout_seconds, "resource.recovery_timeout_seconds")
    check_timeout(config.resource.recovery_shutdown_cleanup_timeout_seconds, "resource.recovery_shutdown_cleanup_timeout_seconds")

    # Shutdown
    check_timeout(config.shutdown.sm_drain_timeout_seconds, "shutdown.sm_drain_timeout_seconds")
    check_timeout(config.shutdown.logger_flush_timeout_seconds, "shutdown.logger_flush_timeout_seconds")

    # cancel timeouts only accept operation kinds
    allowed_cancel_keys = {
        "perception.listen", "perception.read", "perception.look",
        "cognition.reasoner", "action.speak", "action.tool", "action.rest"
    }
    for k in config.cancel.abort_timeout_seconds.by_kind:
        if k not in allowed_cancel_keys:
            raise ConfigValueError(f"Invalid cancel timeout kind: {k}")
    for k in config.cancel.force_abort_timeout_seconds.by_kind:
        if k not in allowed_cancel_keys:
            raise ConfigValueError(f"Invalid cancel timeout kind: {k}")

    # resource timeouts only accept stable ResourceKeys
    # stable resource key list from spec:
    # "backend.cognition.reasoner.llm"
    # "core.audio.input"
    # Wait, the spec says: `resource.*_timeout_seconds.by_kind` keys must be from stable ResourceKey namespace, e.g. "backend.cognition.reasoner.llm", "core.audio.input", ...
    # We will just check if they are dotted paths and not operation kinds for now, or match a strict registry. Let's list the known ones.
    # Actually, the registry is in Ch 5 §3.1. We can at least reject if it looks like an operation kind or `backend.llm`.
    allowed_resource_keys = {
        "core.audio.input",
        "core.audio.output",
        "core.display",
        "core.camera",
        "core.gpio",
        "backend.perception.listen.asr",
        "backend.perception.look.vision",
        "backend.cognition.reasoner.llm",
        "backend.action.speak.tts",
        "backend.action.tool.executor",
        "input.button",
        "input.voice_wake",
        "input.external_message",
        "adaptor.mqtt"
    }
    for k in config.resource.startup_timeout_seconds.by_kind:
        if k not in allowed_resource_keys:
            raise ConfigValueError(f"Invalid resource timeout key: {k}")
    for k in config.resource.stop_timeout_seconds.by_kind:
        if k not in allowed_resource_keys:
            raise ConfigValueError(f"Invalid resource timeout key: {k}")

    # Audio math
    def check_positive_int(value, path):
        if type(value) is not int or value <= 0:
            raise ConfigValueError(f"{path} must be a positive integer")

    _validate_display_profile(config.core.display)
    check_positive_int(config.core.camera.width, "core.camera.width")
    check_positive_int(config.core.camera.height, "core.camera.height")
    if config.core.camera.format == "YUV" and (
        config.core.camera.width % 2 or config.core.camera.height % 4
    ):
        raise ConfigValueError(
            "core.camera YUV I420 width must be even and height divisible by 4"
        )
    if type(config.core.camera.quality) is not int or not 1 <= config.core.camera.quality <= 100:
        raise ConfigValueError("core.camera.quality must be an integer in 1..100")

    def check_model_path(driver, model_path, path):
        if driver != "mock":
            if model_path is None or not model_path.is_file():
                raise ConfigValueError(f"{path} is required for real driver and must name an existing file")


    ac = config.core.audio
    if (
        type(ac.output.volume_percent) is not int
        or not 0 <= ac.output.volume_percent <= 100
    ):
        raise ConfigValueError(
            "core.audio.output.volume_percent must be an integer in 0..100"
        )
    container_bytes = {"s16_le": 2, "s32_le": 4}
    for path, fmt, duration in (
        ("core.audio.input", ac.input.stream_format, ac.input.frame_duration_ms),
        ("core.audio.output", ac.output.stream_format, 1_000),
    ):
        check_positive_int(fmt.sample_rate, f"{path}.stream_format.sample_rate")
        check_positive_int(fmt.channels, f"{path}.stream_format.channels")
        check_positive_int(duration, f"{path}.frame_duration_ms")
        frame_bytes = (
            fmt.sample_rate * duration / 1000
            * fmt.channels * container_bytes[fmt.sample_format]
        )
        if not frame_bytes.is_integer():
            raise ConfigValueError(f"{path} frame bytes must be an exact integer")

    # Log rotate
    if config.log.rotate_max_bytes > 0 and config.log.rotate_backup_count <= 0:
        raise ConfigValueError("log.rotate_backup_count must be > 0 if rotate_max_bytes > 0")

    # Real drivers require valid paths and the fixed M6 camera/runtime contract.
    vision = config.perception.look.adapter
    if vision.driver == "mock":
        if vision.model_path is not None or vision.runtime_python is not None:
            raise ConfigValueError("perception.look.adapter mock cannot contain real-only fields")
    elif vision.driver == "yolo26s":
        _required_absolute_path(vision.model_path, "perception.look.adapter.model_path")
        _required_absolute_path(vision.runtime_python, "perception.look.adapter.runtime_python")
        camera = config.core.camera
        if (camera.driver != "picamera2" or camera.format != "JPEG"
                or camera.width != 1640 or camera.height != 1232 or camera.quality != 90):
            raise ConfigValueError("M6 Vision requires PiCamera JPEG 1640x1232 quality 90")
        if config.perception.timeout_seconds.look != 5.0:
            raise ConfigValueError("M6 Vision requires perception.timeout_seconds.look == 5.0")
        if config.resource.startup_timeout_seconds.by_kind.get(
                "backend.perception.look.vision") != 30.0:
            raise ConfigValueError("M6 Vision requires a 30s startup timeout")
    else:
        raise ConfigValueError("perception.look.adapter.driver is unsupported")
    _validate_m4b_llm(config)
    _validate_m4a_asr(config.perception.listen.adapter)
    _validate_m4a_tts(config.action.tts)

    audio_real_fields = (
        ac.input.device, ac.input.native_format, ac.input.channel_index,
        ac.input.valid_bits, ac.input.valid_bits_alignment, ac.input.resampler,
        ac.output.device, ac.output.native_format,
    )
    if ac.driver in {"mock", "null"} and any(value is not None for value in audio_real_fields):
        raise ConfigValueError("core.audio mock/null cannot contain real-only fields")
    if ac.driver == "alsa":
        _validate_alsa_option_a(ac)
    if ac.driver not in {"mock", "null", "alsa"}:
        raise ConfigValueError(f"core.audio.driver is unsupported: {ac.driver}")

    _validate_display_driver(config.core.display)

    # Audio input / TTS format match
    if config.action.tts.driver not in {"mock", "null"}:
        # Candidate-specific adapters must declare their native PCM format later.
        fmt = ac.output.stream_format
        if fmt.sample_rate != 16000 or fmt.channels != 1 or fmt.sample_format != "s16_le":
            raise ConfigValueError("Audio input format must match TTS output format (16000Hz, 1ch, 16bit)")

    _validate_button_gpio(config.core.gpio, config.input_sources.button)


def _validate_display_profile(display) -> None:
    selected_display = {
        "profile": "DSP-PROFILE-OLED-128",
        "width": 128,
        "height": 128,
        "pixel_format": "rgb565",
        "rotation": 0,
        "byte_order": "msb_first",
        "frame_buffer_bytes": 32768,
    }
    for field, expected in selected_display.items():
        if getattr(display, field) != expected:
            raise ConfigValueError(
                f"core.display.{field} must be {expected!r} for DSP-PROFILE-OLED-128"
            )


def _validate_display_driver(display, *, verify_artifact=True) -> None:
    display_real_fields = (
        display.native_library_path, display.native_library_sha256,
        display.native_abi_version, display.spi_device, display.spi_speed_hz,
        display.spi_mode, display.spi_chip_select, display.gpio_chip_index,
        display.dc_bcm, display.reset_bcm,
    )
    if display.driver in {"mock", "null"} and any(value is not None for value in display_real_fields):
        raise ConfigValueError("core.display mock/null cannot contain real-only fields")
    if display.driver == "ssd1351":
        _validate_ssd1351(display, verify_artifact=verify_artifact)
    elif display.driver not in {"mock", "null"}:
        raise ConfigValueError(f"core.display.driver is unsupported: {display.driver}")


def _validate_button_gpio(gpio, button) -> None:
    # GPIO pin uniqueness
    pins = set()
    for name, p in gpio.pins.items():
        if p.pin in pins:
            raise ConfigValueError(f"Duplicate physical GPIO pin: {p.pin}")
        pins.add(p.pin)

    button_pin = gpio.pins.get(button.conversation_pin)
    if button.short_press_min_ms <= 0:
        raise ConfigValueError("input_sources.button.short_press_min_ms must be positive")
    if button.long_press_min_ms <= button.short_press_min_ms:
        raise ConfigValueError("input_sources.button.long_press_min_ms must exceed short_press_min_ms")
    if button_pin is not None and button.short_press_min_ms < button_pin.debounce_ms:
        raise ConfigValueError("input_sources.button.short_press_min_ms must be >= GPIO debounce_ms")


def _required_absolute_path(value, path: str, *, directory: bool = False) -> None:
    from pathlib import Path

    if not isinstance(value, Path) or not value.is_absolute():
        raise ConfigValueError(f"{path} is required and must be an absolute path")
    if directory and not value.is_dir():
        raise ConfigValueError(f"{path} must name an existing directory")
    if not directory and not value.is_file():
        raise ConfigValueError(f"{path} must name an existing file")


def _validate_m4a_asr(asr) -> None:
    path = "perception.listen.adapter"
    real_fields = (
        asr.engine_name, asr.model_path, asr.worker_path, asr.runtime_python,
        asr.vad_model_path, asr.artifact_lock_path, asr.language,
        asr.dsp_profile, asr.decoder_profile,
    )
    if asr.driver in {"mock", "null"}:
        if any(value is not None for value in real_fields):
            raise ConfigValueError(f"{path} mock/null cannot contain real-only fields")
        return
    if asr.driver != "whispercpp":
        raise ConfigValueError(f"{path}.driver is unsupported: {asr.driver}")
    exact = {
        "engine_name": "whisper.cpp-1.9.2",
        "language": "zh-TW",
        "dsp_profile": "silero-6.2.1-endpoint-v1",
        "decoder_profile": "p0-greedy-best-of-1",
    }
    for field, expected in exact.items():
        if getattr(asr, field) != expected:
            raise ConfigValueError(f"{path}.{field} must be {expected!r}")
    for field in ("model_path", "worker_path", "runtime_python", "vad_model_path", "artifact_lock_path"):
        _required_absolute_path(getattr(asr, field), f"{path}.{field}")


def _validate_m4b_llm(config) -> None:
    llm = config.cognition.llm
    path = "cognition.llm"
    real_fields = (
        llm.runtime_python,
        llm.model_path,
        llm.product_profile_path,
        llm.artifact_lock_path,
        llm.profile_id,
    )
    if llm.driver == "mock":
        if any(value is not None for value in real_fields):
            raise ConfigValueError(f"{path} mock cannot contain real-only fields")
    elif llm.driver == "litert_lm":
        m5 = llm.profile_id == "core-m5-tool-001"
        for field in (("runtime_python", "model_path", "product_profile_path") if m5 else
                      ("runtime_python", "model_path", "product_profile_path", "artifact_lock_path")):
            _required_absolute_path(getattr(llm, field), f"{path}.{field}")
        if m5:
            if (llm.artifact_lock_path is not None or
                    not config.perception.listen.enabled or not config.perception.look.enabled or
                    not config.action.speak.enabled or not config.action.tool.enabled or
                    config.perception.read.enabled != config.adaptors.mqtt.policy.enabled or
                    config.input_sources.external_message.policy.enabled != config.adaptors.mqtt.policy.enabled or
                    config.input_sources.voice_wake.policy.enabled or
                    config.core.audio.driver != "alsa" or
                    config.perception.listen.adapter.driver != "whispercpp" or
                    config.action.tts.driver != "sherpa_matcha" or
                    ((config.core.camera.driver, config.perception.look.adapter.driver)
                     not in {("mock", "mock"), ("picamera2", "yolo26s")})):
                raise ConfigValueError("M5.tool capability combination is invalid")
            from sbd.cognition.litert_lm.m5_profile import M5ProfileError, load_m5_profile
            try:
                load_m5_profile(llm.product_profile_path)
            except M5ProfileError:
                raise ConfigValueError("cognition.llm.product_profile_path invalid M5 profile") from None
        elif llm.profile_id == "core-m4b-cognition-001":
            if (config.perception.read.enabled or config.perception.look.enabled or
                    config.action.tool.enabled or config.input_sources.external_message.policy.enabled or
                    config.adaptors.mqtt.policy.enabled):
                raise ConfigValueError("real M4B requires listen-only capabilities")
            from sbd.cognition.litert_lm.lock import LLMLockError, load_product_profile
            try:
                load_product_profile(llm.product_profile_path)
            except LLMLockError:
                raise ConfigValueError("cognition.llm.product_profile_path invalid profile") from None
        else:
            raise ConfigValueError(f"{path}.profile_id unsupported")
    else:
        raise ConfigValueError(f"{path}.driver is unsupported: {llm.driver}")

    import math
    for field in (
        "child_ready_timeout_seconds", "generation_timeout_seconds",
        "terminal_grace_seconds", "child_terminate_timeout_seconds",
        "child_kill_wait_timeout_seconds",
    ):
        actual = getattr(llm, field)
        if type(actual) not in (int, float) or not math.isfinite(actual) or actual <= 0:
            raise ConfigValueError(f"{path}.{field} must be finite and positive")

    abort_timeout = config.cancel.abort_timeout_seconds.by_kind.get(
        "cognition.reasoner"
    )
    if type(abort_timeout) not in (int, float) or abort_timeout != 0.5:
        raise ConfigValueError(
            "cancel.abort_timeout_seconds.by_kind.cognition.reasoner must be 0.5"
        )
    minimum_recovery = llm.child_terminate_timeout_seconds + llm.child_kill_wait_timeout_seconds
    if llm.driver == "litert_lm" and config.resource.recovery_timeout_seconds <= minimum_recovery:
        raise ConfigValueError(
            "resource.recovery_timeout_seconds cannot cover LLM rebuild and cleanup"
        )


def _validate_m4a_tts(tts) -> None:
    path = "action.tts"
    if tts.voice_profile not in {"baseline", "r1"}:
        raise ConfigValueError(f"{path}.voice_profile is unsupported")
    if tts.driver in {"mock", "null"} and tts.voice_profile != "baseline":
        raise ConfigValueError(f"{path}.voice_profile requires real TTS")
    real_fields = (
        tts.engine_name, tts.model_path, tts.vocoder_path, tts.runtime_python,
        tts.artifact_lock_path, tts.voice_id, tts.native_sample_rate,
        tts.native_channels, tts.native_sample_format,
    )
    if tts.driver in {"mock", "null"}:
        if any(value is not None for value in real_fields):
            raise ConfigValueError(f"{path} mock/null cannot contain real-only fields")
        return
    if tts.driver != "sherpa_matcha":
        raise ConfigValueError(f"{path}.driver is unsupported: {tts.driver}")
    exact = {
        "engine_name": "sherpa-onnx-1.13.5-matcha",
        "voice_id": "matcha-r1-sid-0" if tts.voice_profile == "r1" else "matcha-zh-en-default-sid-0",
        "native_sample_rate": 16000,
        "native_channels": 1,
        "native_sample_format": "s16_le",
    }
    for field, expected in exact.items():
        if getattr(tts, field) != expected:
            raise ConfigValueError(f"{path}.{field} must be {expected!r}")
    _required_absolute_path(tts.model_path, f"{path}.model_path", directory=True)
    fields = ("vocoder_path", "runtime_python")
    if tts.voice_profile == "baseline":
        fields += ("artifact_lock_path",)
    elif tts.artifact_lock_path is not None:
        raise ConfigValueError(f"{path}.artifact_lock_path must be null for the R1 profile")
    for field in fields:
        _required_absolute_path(getattr(tts, field), f"{path}.{field}")


def _validate_ssd1351(display, *, verify_artifact=True) -> None:
    import hashlib
    import re

    required = {
        "native_library_path": display.native_library_path,
        "native_library_sha256": display.native_library_sha256,
        "native_abi_version": display.native_abi_version,
        "spi_device": display.spi_device,
        "spi_speed_hz": display.spi_speed_hz,
        "spi_mode": display.spi_mode,
        "spi_chip_select": display.spi_chip_select,
        "gpio_chip_index": display.gpio_chip_index,
        "dc_bcm": display.dc_bcm,
        "reset_bcm": display.reset_bcm,
    }
    for field, value in required.items():
        if value is None:
            raise ConfigValueError(f"core.display.{field} is required for ssd1351")
    library = display.native_library_path
    if not library.is_file():
        raise ConfigValueError("core.display.native_library_path must name a regular file")
    digest = display.native_library_sha256
    if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
        raise ConfigValueError("core.display.native_library_sha256 must be 64 lowercase hex characters")
    if verify_artifact and hashlib.sha256(library.read_bytes()).hexdigest() != digest:
        raise ConfigValueError("core.display.native_library_sha256 does not match artifact")
    exact = {
        "native_abi_version": 1,
        "spi_device": "/dev/spidev0.0",
        "spi_speed_hz": 4_000_000,
        "spi_mode": 0,
        "spi_chip_select": 0,
        "dc_bcm": 24,
        "reset_bcm": 25,
    }
    for field, expected in exact.items():
        if getattr(display, field) != expected:
            raise ConfigValueError(f"core.display.{field} must be {expected!r}")
    if (
        type(display.gpio_chip_index) is not int
        or not 0 <= display.gpio_chip_index <= 2_147_483_647
    ):
        raise ConfigValueError(
            "core.display.gpio_chip_index must be an integer in 0..2147483647"
        )
    if display.dc_bcm == display.reset_bcm or {display.dc_bcm, display.reset_bcm} & {8, 10, 11}:
        raise ConfigValueError("core.display DC/reset pins conflict with selected SPI fixture")


def _validate_alsa_option_a(audio) -> None:
    """Validate the P4-selected M3 Option A mapping before any ALSA import."""
    input_config, output_config = audio.input, audio.output
    required = {
        "input.device": input_config.device,
        "input.native_format": input_config.native_format,
        "input.channel_index": input_config.channel_index,
        "input.valid_bits": input_config.valid_bits,
        "input.valid_bits_alignment": input_config.valid_bits_alignment,
        "input.resampler": input_config.resampler,
        "output.device": output_config.device,
        "output.native_format": output_config.native_format,
    }
    for field, value in required.items():
        if value is None:
            raise ConfigValueError(f"core.audio.{field} is required for alsa")
    for path, device in (("input", input_config.device), ("output", output_config.device)):
        if not device.startswith("hw:") or device.startswith("plughw:"):
            raise ConfigValueError(f"core.audio.{path}.device must be a direct hw: device")

    native = (48_000, 2, "s32_le")
    stream = (16_000, 1, "s16_le")

    def fields(fmt):
        return (fmt.sample_rate, fmt.channels, fmt.sample_format)

    if fields(input_config.native_format) != native:
        raise ConfigValueError("core.audio.input.native_format must be 48000/2/s32_le")
    if fields(input_config.stream_format) != stream:
        raise ConfigValueError("core.audio.input.stream_format must be 16000/1/s16_le")
    if input_config.frame_duration_ms != 20:
        raise ConfigValueError("core.audio.input.frame_duration_ms must be 20")
    if input_config.channel_index not in {0, 1}:
        raise ConfigValueError("core.audio.input.channel_index must be 0 or 1")
    if input_config.valid_bits != 24:
        raise ConfigValueError("core.audio.input.valid_bits must be 24")
    if input_config.valid_bits_alignment != "msb":
        raise ConfigValueError("core.audio.input.valid_bits_alignment must be msb")
    if input_config.resampler != "samplerate.sinc_best":
        raise ConfigValueError("core.audio.input.resampler must be samplerate.sinc_best")
    if fields(output_config.native_format) != native:
        raise ConfigValueError(
            "core.audio.output.native_format must be 48000/2/s32_le"
        )
    if fields(output_config.stream_format) not in {native, stream}:
        raise ConfigValueError(
            "core.audio.output.stream_format must be 48000/2/s32_le or 16000/1/s16_le"
        )
