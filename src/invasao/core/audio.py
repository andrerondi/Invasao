from __future__ import annotations

from array import array
import math
import random
import pygame


SAMPLE_RATE = 22050


def _midi_to_hz(note: int) -> float:
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def _synthesize_tone(
    duration: float,
    freq_start: float,
    freq_end: float | None = None,
    waveform: str = "square",
    volume: float = 0.25,
    noise_mix: float = 0.0,
) -> bytes:
    """Sintetiza PCM 16-bit mono em memória sem dependências externas."""
    total_samples = max(1, int(SAMPLE_RATE * duration))
    end_freq = freq_start if freq_end is None else freq_end
    buf = array("h")
    phase = 0.0
    rng = random.Random(42)

    for i in range(total_samples):
        t = i / total_samples
        freq = freq_start + (end_freq - freq_start) * t
        phase += 2.0 * math.pi * freq / SAMPLE_RATE

        if waveform == "square":
            sample = 1.0 if math.sin(phase) >= 0.0 else -1.0
        elif waveform == "saw":
            sample = 2.0 * ((phase / (2.0 * math.pi)) % 1.0) - 1.0
        else:
            sample = math.sin(phase)

        if noise_mix > 0.0:
            noise = rng.uniform(-1.0, 1.0)
            sample = sample * (1.0 - noise_mix) + noise * noise_mix

        attack = min(1.0, i / max(1, int(SAMPLE_RATE * 0.008)))
        decay = (1.0 - t) ** 1.4
        amp = int(max(-32767, min(32767, sample * volume * attack * decay * 32767)))
        buf.append(amp)

    return buf.tobytes()


def _synthesize_arpeggio(notes: list[float], note_duration: float, volume: float = 0.25) -> bytes:
    chunks = bytearray()
    for freq in notes:
        chunks.extend(_synthesize_tone(note_duration, freq, freq * 1.02, "square", volume))
    return bytes(chunks)


def _synthesize_music_loop(
    bpm: float,
    lead_notes: list[int | None],
    bass_notes: list[int | None],
    lead_wave: str = "square",
    volume: float = 0.14,
) -> bytes:
    """Sintetiza um loop musical chiptune de 2 camadas (lead + baixo) perfeitamente cíclico."""
    step_duration = 60.0 / bpm / 2.0  # colcheia (8th note)
    step_samples = max(1, int(SAMPLE_RATE * step_duration))
    total_steps = max(len(lead_notes), len(bass_notes))
    buf = array("h")

    lead_phase = 0.0
    bass_phase = 0.0
    fade_edge = max(1, int(SAMPLE_RATE * 0.015))
    total_samples = total_steps * step_samples

    for step in range(total_steps):
        l_midi = lead_notes[step % len(lead_notes)]
        b_midi = bass_notes[step % len(bass_notes)]
        l_freq = _midi_to_hz(l_midi) if l_midi is not None else 0.0
        b_freq = _midi_to_hz(b_midi) if b_midi is not None else 0.0

        for i in range(step_samples):
            t_step = i / step_samples
            env = min(1.0, i / max(1, int(SAMPLE_RATE * 0.006))) * ((1.0 - t_step * 0.45) ** 1.1)

            lead_sample = 0.0
            if l_freq > 0.0:
                lead_phase += 2.0 * math.pi * l_freq / SAMPLE_RATE
                if lead_wave == "square":
                    lead_sample = 0.55 if math.sin(lead_phase) >= 0.0 else -0.55
                else:
                    lead_sample = math.sin(lead_phase) * 0.7

            bass_sample = 0.0
            if b_freq > 0.0:
                bass_phase += 2.0 * math.pi * b_freq / SAMPLE_RATE
                # Onda triangular/seno encorpada para o baixo
                bass_sample = (2.0 * abs(2.0 * ((bass_phase / (2.0 * math.pi)) % 1.0) - 1.0) - 1.0) * 0.65

            sample_idx = step * step_samples + i
            loop_fade = 1.0
            if sample_idx < fade_edge:
                loop_fade = sample_idx / fade_edge
            elif sample_idx > total_samples - fade_edge:
                loop_fade = (total_samples - sample_idx) / fade_edge

            mixed = (lead_sample * 0.55 + bass_sample * 0.65) * env * loop_fade * volume
            amp = int(max(-32767, min(32767, mixed * 32767)))
            buf.append(amp)

    return buf.tobytes()


class SoundBank:
    """Banco de SFX e música chiptune procedural com canais dedicados."""

    def __init__(
        self,
        enabled: bool = True,
        muted: bool = False,
        music_muted: bool = False,
        music_volume: float = 0.75,
        sfx_volume: float = 1.0,
    ) -> None:
        self.enabled = False
        self.muted = muted
        self.music_muted = music_muted
        self.music_volume = max(0.0, min(1.0, music_volume))
        self.sfx_volume = max(0.0, min(1.0, sfx_volume))
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._music_tracks: dict[str, pygame.mixer.Sound] = {}
        self._music_channel: pygame.mixer.Channel | None = None
        self._current_track: str | None = None
        self._ducked = False

        if not enabled:
            return

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(12)
            pygame.mixer.set_reserved(1)
            self._music_channel = pygame.mixer.Channel(0)
            self.enabled = True
            self._build_sounds()
            self._build_music()
        except pygame.error:
            self.enabled = False

    def _build_sounds(self) -> None:
        raw_clips = {
            "shoot": _synthesize_tone(0.08, 880.0, 310.0, "square", 0.14),
            "enemy_shoot": _synthesize_tone(0.11, 420.0, 170.0, "saw", 0.11),
            "alien_hit": _synthesize_tone(0.07, 320.0, 200.0, "square", 0.17),
            "alien_explode": _synthesize_tone(0.16, 220.0, 55.0, "saw", 0.22, noise_mix=0.55),
            "shield_hit": _synthesize_tone(0.08, 620.0, 480.0, "sine", 0.19, noise_mix=0.2),
            "player_hit": _synthesize_tone(0.32, 180.0, 42.0, "saw", 0.28, noise_mix=0.65),
            "powerup": _synthesize_arpeggio([523.25, 659.25, 783.99, 1046.5], 0.05, 0.18),
            "ufo_explode": _synthesize_arpeggio([784.0, 587.0, 440.0, 220.0], 0.06, 0.21),
            "wave_clear": _synthesize_arpeggio([440.0, 554.37, 659.25, 880.0], 0.08, 0.20),
            "boss_warn": _synthesize_tone(0.35, 160.0, 240.0, "saw", 0.20, noise_mix=0.15),
            "game_over": _synthesize_arpeggio([392.0, 349.23, 311.13, 261.63], 0.14, 0.22),
            "ui_click": _synthesize_tone(0.04, 700.0, 920.0, "sine", 0.14),
            "emp": _synthesize_tone(0.45, 920.0, 75.0, "saw", 0.26, noise_mix=0.35),
            "dash": _synthesize_tone(0.11, 480.0, 1080.0, "sine", 0.16, noise_mix=0.2),
            "upgrade": _synthesize_arpeggio([523.25, 659.25, 783.99, 1046.5, 1318.5], 0.06, 0.20),
            "achievement": _synthesize_arpeggio([659.25, 783.99, 987.77, 1318.5], 0.07, 0.20),
        }
        for name, pcm in raw_clips.items():
            self._sounds[name] = pygame.mixer.Sound(buffer=pcm)

    def _build_music(self) -> None:
        # Tema do Menu: atmosfera espacial synthwave em Lá menor (Am - F - C - G)
        menu_lead = [
            69, 72, 76, 79, 76, 72, 69, 72,
            65, 69, 72, 76, 72, 69, 65, 69,
            72, 76, 79, 84, 79, 76, 72, 76,
            67, 71, 74, 79, 74, 71, 67, None,
        ]
        menu_bass = [
            45, None, 45, 45, 45, None, 45, 45,
            41, None, 41, 41, 41, None, 41, 41,
            48, None, 48, 48, 48, None, 48, 48,
            43, None, 43, 43, 43, None, 43, 47,
        ]
        # Tema de Combate: energia arcade rápida
        gameplay_lead = [
            69, None, 72, 76, None, 74, 72, 71,
            69, 72, 76, 81, 79, 76, 74, None,
            65, None, 69, 72, 74, 72, 69, 67,
            64, 67, 71, 76, 74, 71, 67, None,
        ]
        gameplay_bass = [
            45, 45, 57, 45, 45, 57, 45, 45,
            45, 45, 57, 45, 43, 43, 55, 43,
            41, 41, 53, 41, 41, 53, 41, 41,
            40, 40, 52, 40, 43, 47, 52, 43,
        ]
        # Tema de Chefe (Boss): tensão em Mi menor cromático
        boss_lead = [
            64, 64, 67, 64, 70, 69, 67, 64,
            64, 64, 71, 64, 72, 71, 69, 67,
            63, 63, 66, 63, 69, 67, 66, 63,
            64, 67, 71, 76, 75, 74, 71, 67,
        ]
        boss_bass = [
            40, 40, 40, 52, 40, 40, 52, 40,
            40, 40, 40, 52, 40, 40, 55, 52,
            39, 39, 39, 51, 39, 39, 51, 39,
            40, 40, 43, 47, 52, 47, 43, 40,
        ]

        self._music_tracks = {
            "menu": pygame.mixer.Sound(
                buffer=_synthesize_music_loop(108.0, menu_lead, menu_bass, lead_wave="sine", volume=0.14)
            ),
            "gameplay": pygame.mixer.Sound(
                buffer=_synthesize_music_loop(138.0, gameplay_lead, gameplay_bass, lead_wave="square", volume=0.12)
            ),
            "boss": pygame.mixer.Sound(
                buffer=_synthesize_music_loop(156.0, boss_lead, boss_bass, lead_wave="square", volume=0.13)
            ),
        }

    def play(self, name: str) -> None:
        """Toca um efeito sonoro respeitando o volume de SFX."""
        if not self.enabled or self.muted or self.sfx_volume <= 0.0:
            return
        sound = self._sounds.get(name)
        if sound is not None:
            sound.set_volume(self.sfx_volume)
            sound.play()

    def play_music(self, track_name: str, ducked: bool = False) -> None:
        """Inicia ou alterna a trilha musical contínua respeitando volume de música."""
        self._ducked = ducked
        if not self.enabled or self._music_channel is None:
            self._current_track = track_name
            return

        if self.muted or self.music_muted or self.music_volume <= 0.0:
            self._current_track = track_name
            self._music_channel.stop()
            return

        volume = self.music_volume * (0.32 if ducked else 1.0)
        if self._current_track == track_name and self._music_channel.get_busy():
            self._music_channel.set_volume(volume)
            return

        track = self._music_tracks.get(track_name)
        if track is None:
            return
        self._current_track = track_name
        self._music_channel.set_volume(volume)
        self._music_channel.play(track, loops=-1, fade_ms=350)

    def stop_music(self) -> None:
        if self.enabled and self._music_channel is not None:
            self._music_channel.stop()
        self._current_track = None

    def toggle_mute(self) -> bool:
        """Alterna o mudo global (SFX + música) e atualiza o canal musical."""
        self.muted = not self.muted
        self._sync_music_state()
        return self.muted

    def toggle_music_mute(self) -> bool:
        """Alterna apenas o mudo da música."""
        self.music_muted = not self.music_muted
        self._sync_music_state()
        return self.music_muted

    def set_volumes(self, music_volume: float, sfx_volume: float) -> None:
        self.music_volume = max(0.0, min(1.0, music_volume))
        self.sfx_volume = max(0.0, min(1.0, sfx_volume))
        self._sync_music_state()

    def _sync_music_state(self) -> None:
        if not self.enabled or self._music_channel is None:
            return
        if self.muted or self.music_muted or self.music_volume <= 0.0:
            self._music_channel.stop()
        elif self._current_track is not None:
            track = self._music_tracks.get(self._current_track)
            if track is not None:
                self._music_channel.set_volume(self.music_volume * (0.32 if self._ducked else 1.0))
                self._music_channel.play(track, loops=-1, fade_ms=250)
