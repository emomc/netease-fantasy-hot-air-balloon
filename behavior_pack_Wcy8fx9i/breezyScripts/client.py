# -*- coding: utf-8 -*-

import math

import mod.client.extraClientApi as clientApi


ClientSystem = clientApi.GetClientSystemCls()
NAMESPACE = "emomcemchxrqq"
MOD_NAMESPACE = "BreezyNetEase"
CONTROL_EVENT = "BreezyBalloonControl"


class BreezyClientSystem(ClientSystem):

    def __init__(self, namespace, system_name):
        ClientSystem.__init__(self, namespace, system_name)
        self._level_id = clientApi.GetLevelId()
        self._tick = 0
        self._space_pressed = False
        self._jump_pressed = False
        engine_namespace = clientApi.GetEngineNamespace()
        engine_system = clientApi.GetEngineSystemName()
        self.ListenForEvent(engine_namespace, engine_system, "OnScriptTickClient", self, self._on_tick)
        self.ListenForEvent(engine_namespace, engine_system, "OnKeyPressInGame", self, self._on_key_press)
        self.ListenForEvent(engine_namespace, engine_system, "ClientJumpButtonPressDownEvent", self, self._on_jump_press)
        self.ListenForEvent(engine_namespace, engine_system, "ClientJumpButtonReleaseEvent", self, self._on_jump_release)

    def Destroy(self):
        self.UnListenAllEvents()

    def _on_tick(self, args=None):
        self._tick += 1
        self._send_balloon_control()

    def _on_key_press(self, args):
        key = str(args.get("key"))
        value = args.get("isDown")
        is_down = value is True or str(value).lower() not in ("", "0", "false", "none")
        if key == "32":
            self._space_pressed = is_down

    def _on_jump_press(self, args):
        self._jump_pressed = True
        try:
            player_id = clientApi.GetLocalPlayerId()
            if clientApi.GetEngineCompFactory().CreatePlayer(player_id).isRiding():
                args["continueJump"] = False
        except Exception:
            pass

    def _on_jump_release(self, args):
        self._jump_pressed = False

    def _send_balloon_control(self):
        try:
            player_id = clientApi.GetLocalPlayerId()
            factory = clientApi.GetEngineCompFactory()
            player_comp = factory.CreatePlayer(player_id)
            is_riding = bool(player_comp.isRiding())
            if not is_riding:
                self.NotifyToServer(CONTROL_EVENT, {"move": [0.0, 0.0], "forward": 0.0, "look_y": 0.0, "up": False})
                return

            input_comp = factory.CreateActorMotion(player_id)
            input_vector = input_comp.GetInputVector() or (0.0, 0.0)
            left = max(-1.0, min(1.0, float(input_vector[0])))
            forward = max(-1.0, min(1.0, float(input_vector[1])))
            rot = factory.CreateRot(player_id).GetRot() or (0.0, 0.0)
            direction = clientApi.GetDirFromRot((0.0, float(rot[1])))
            look_direction = clientApi.GetDirFromRot((float(rot[0]), float(rot[1])))
            fx, fz = float(direction[0]), float(direction[2])
            # GetInputVector returns (left, forward); rotate both into world X/Z.
            move_x = fx * forward + fz * left
            move_z = fz * forward - fx * left
            magnitude = math.sqrt(move_x * move_x + move_z * move_z)
            if magnitude > 1.0:
                move_x /= magnitude
                move_z /= magnitude
            up = self._jump_pressed or self._space_pressed
            self.NotifyToServer(CONTROL_EVENT, {
                "move": [move_x, move_z],
                "forward": forward,
                "look_y": float(look_direction[1]),
                "up": bool(up),
                "yaw": float(rot[1]),
            })
        except Exception:
            return
