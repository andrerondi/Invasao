from __future__ import annotations

from dataclasses import dataclass
import pygame

try:
    from pygame._sdl2 import controller as sdl_controller
except ImportError:  # pragma: no cover
    sdl_controller = None


@dataclass
class PadAxisState:
    """Estado normalizado de movimento e gatilho de um controle."""

    move_left: bool = False
    move_right: bool = False
    fire_trigger: bool = False


class GamepadManager:
    """Gerencia até 2 controles padrão Xbox/PS/Switch via SDL GameController com rumble e hot-plug."""

    DEADZONE = 0.32
    TRIGGER_THRESHOLD = 0.45

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = False
        self._controllers: list[object] = []
        self._instance_to_slot: dict[int, int] = {}

        if not enabled or sdl_controller is None:
            return

        try:
            pygame.joystick.init()
            sdl_controller.init()
            self.enabled = True
            self.refresh_all()
        except pygame.error:
            self.enabled = False

    def refresh_all(self) -> None:
        """Reconecta controles já plugados no sistema."""
        if not self.enabled or sdl_controller is None:
            return
        self._controllers.clear()
        self._instance_to_slot.clear()
        try:
            count = sdl_controller.get_count()
            for idx in range(count):
                if sdl_controller.is_controller(idx):
                    self.add_device(idx)
        except pygame.error:
            pass

    def add_device(self, device_index: int) -> int | None:
        """Adiciona controle recém-conectado (hot-plug) e retorna seu slot (0 ou 1)."""
        if not self.enabled or sdl_controller is None:
            return None
        try:
            if not sdl_controller.is_controller(device_index):
                return None
            ctrl = sdl_controller.Controller(device_index)
            inst_id = int(ctrl.id)
            if inst_id in self._instance_to_slot:
                return self._instance_to_slot[inst_id]
            if len(self._controllers) >= 2:
                return None
            slot = len(self._controllers)
            self._controllers.append(ctrl)
            self._instance_to_slot[inst_id] = slot
            return slot
        except pygame.error:
            return None

    def remove_device(self, instance_id: int) -> None:
        """Remove controle desconectado e reorganiza slots ativos."""
        if instance_id not in self._instance_to_slot:
            return
        slot = self._instance_to_slot.pop(instance_id)
        if 0 <= slot < len(self._controllers):
            ctrl = self._controllers.pop(slot)
            try:
                ctrl.quit()
            except pygame.error:
                pass
        self._instance_to_slot = {
            int(c.id): idx for idx, c in enumerate(self._controllers)
        }

    def slot_for_instance(self, instance_id: int) -> int | None:
        return self._instance_to_slot.get(instance_id)

    @property
    def connected_count(self) -> int:
        return len(self._controllers)

    def controller_names(self) -> list[str]:
        names: list[str] = []
        for ctrl in self._controllers:
            try:
                names.append(str(ctrl.name))
            except pygame.error:
                names.append("Controle")
        return names

    def poll_slot(self, slot: int) -> PadAxisState:
        """Lê analógico esquerdo, D-Pad e gatilho direito (RT) com zona morta limpa."""
        if not (0 <= slot < len(self._controllers)):
            return PadAxisState()

        ctrl = self._controllers[slot]
        try:
            raw_x = ctrl.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32767.0
            dpad_left = bool(ctrl.get_button(pygame.CONTROLLER_BUTTON_DPAD_LEFT))
            dpad_right = bool(ctrl.get_button(pygame.CONTROLLER_BUTTON_DPAD_RIGHT))
            raw_rt = ctrl.get_axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT) / 32767.0
        except pygame.error:
            return PadAxisState()

        move_left = dpad_left or (raw_x < -self.DEADZONE)
        move_right = dpad_right or (raw_x > self.DEADZONE)
        if move_left and move_right:
            move_left = False
            move_right = False

        return PadAxisState(
            move_left=move_left,
            move_right=move_right,
            fire_trigger=raw_rt > self.TRIGGER_THRESHOLD,
        )

    def rumble(self, slot: int | None, low: float, high: float, duration_ms: int) -> None:
        """Aciona vibração no controle indicado (ou em todos se slot is None)."""
        if not self.enabled or not self._controllers:
            return
        targets = (
            self._controllers
            if slot is None
            else ([self._controllers[slot]] if 0 <= slot < len(self._controllers) else [])
        )
        for ctrl in targets:
            try:
                ctrl.rumble(max(0.0, min(1.0, low)), max(0.0, min(1.0, high)), max(10, int(duration_ms)))
            except pygame.error:
                pass
