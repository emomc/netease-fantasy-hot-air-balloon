# -*- coding: utf-8 -*-

import math

import mod.server.extraServerApi as serverApi


ServerSystem = serverApi.GetServerSystemCls()
NAMESPACE = "emomcemchxrqq"
MOD_NAMESPACE = "BreezyNetEase"
CLIENT_SYSTEM = "BreezyClient"
CONTROL_EVENT = "BreezyBalloonControl"
BALLOON = NAMESPACE + ":hot_air_balloon"
BALLOON_ITEM = NAMESPACE + ":hot_air_balloon"

# Each color is a separate creative-menu item. The placed entity still uses
# one identifier and receives its color through minecraft:variant.
BALLOON_COLOR_NAMES = (
    "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
    "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black",
)
BALLOON_ITEM_BY_COLOR = {}
BALLOON_COLOR_BY_ITEM = {}
for _balloon_color, _balloon_name in enumerate(BALLOON_COLOR_NAMES):
    _balloon_item = "%s:hot_air_balloon_%s" % (NAMESPACE, _balloon_name)
    BALLOON_ITEM_BY_COLOR[_balloon_color] = _balloon_item
    BALLOON_COLOR_BY_ITEM[_balloon_item] = _balloon_color
BALLOON_ITEMS = set([BALLOON_ITEM] + list(BALLOON_COLOR_BY_ITEM))

SAND = set(("minecraft:sand", "minecraft:red_sand"))
SHEARS = "minecraft:shears"
TNT = "minecraft:tnt"

DYES = {
    "minecraft:white_dye": 0,
    "minecraft:orange_dye": 1,
    "minecraft:magenta_dye": 2,
    "minecraft:light_blue_dye": 3,
    "minecraft:yellow_dye": 4,
    "minecraft:lime_dye": 5,
    "minecraft:pink_dye": 6,
    "minecraft:gray_dye": 7,
    "minecraft:light_gray_dye": 8,
    "minecraft:cyan_dye": 9,
    "minecraft:purple_dye": 10,
    "minecraft:blue_dye": 11,
    "minecraft:brown_dye": 12,
    "minecraft:green_dye": 13,
    "minecraft:red_dye": 14,
    "minecraft:black_dye": 15,
}


def _item_name(item_dict):
    if not item_dict:
        return None
    return item_dict.get("itemName") or item_dict.get("name")


class BreezyServerSystem(ServerSystem):

    def __init__(self, namespace, system_name):
        ServerSystem.__init__(self, namespace, system_name)
        self._level_id = serverApi.GetLevelId()
        self._factory = serverApi.GetEngineCompFactory()
        self._balloons = {}
        self._balloon_controls = {}
        self._takeoff_y = {}
        # ServerItemUseOnEvent may repeat while the player holds the use button.
        self._placement_last_event = {}
        self._tick = 0
        engine_namespace = serverApi.GetEngineNamespace()
        engine_system = serverApi.GetEngineSystemName()
        for event_name, handler in (
            ("AddEntityServerEvent", self._on_add_entity),
            ("EntityRemoveEvent", self._on_remove_entity),
            ("PlayerDoInteractServerEvent", self._on_player_interact),
            ("PlayerInteractServerEvent", self._on_player_interact_preview),
            ("ServerItemTryUseEvent", self._on_item_try_use),
            ("ServerItemUseOnEvent", self._on_item_use_on),
            ("OnScriptTickServer", self._on_tick),
            ("DamageEvent", self._on_damage),
        ):
            self.ListenForEvent(engine_namespace, engine_system, event_name, self, handler)
        self.ListenForEvent(MOD_NAMESPACE, CLIENT_SYSTEM, CONTROL_EVENT, self, self._on_balloon_control)

    def Destroy(self):
        self.UnListenAllEvents()

    def _state(self, entity_id):
        state = self._balloons.get(entity_id)
        if state is not None:
            return state
        extra = self._factory.CreateExtraData(entity_id)
        saved = extra.GetWholeExtraData()
        state = saved if isinstance(saved, dict) else {}
        state.setdefault("color", 1)
        state.setdefault("litness", 0)
        state.setdefault("sandbags", 0)
        state.setdefault("damage", 0.0)
        self._balloons[entity_id] = state
        self._persist_state(entity_id, state)
        return state

    def _persist_state(self, entity_id, state):
        extra = self._factory.CreateExtraData(entity_id)
        for key, value in state.items():
            extra.SetExtraData(key, value, False)
        extra.SaveExtraData()

    def _on_add_entity(self, args):
        if args.get("engineTypeStr") != BALLOON:
            return
        entity_id = args.get("id")
        if entity_id:
            state = self._state(entity_id)
            state["dimension"] = int(args.get("dimensionId", state.get("dimension", 0)))
            self._persist_state(entity_id, state)
            ride = self._factory.CreateRide(entity_id)
            ride.SetCanOtherPlayerRide(entity_id, True)
            ride.SetEntityLockRider(True)

    def _on_remove_entity(self, args):
        entity_id = args.get("id", args.get("entityId"))
        self._balloons.pop(entity_id, None)
        self._takeoff_y.pop(entity_id, None)

    def _on_player_interact_preview(self, args):
        victim = args.get("victimId")
        item = _item_name(args.get("itemDict"))
        if victim in self._balloons and item == "minecraft:name_tag":
            args["cancel"] = True

    def _on_player_interact(self, args):
        balloon_id = args.get("interactEntityId")
        player_id = args.get("playerId")
        if balloon_id not in self._balloons or not player_id:
            return
        item_dict = args.get("itemDict") or {}
        item_name = _item_name(item_dict)
        state = self._state(balloon_id)
        if item_name in DYES:
            state["color"] = DYES[item_name]
            self._factory.CreateEntityDefinitions(balloon_id).SetVariant(state["color"])
            self._consume_carried(player_id, item_name)
            self._persist_state(balloon_id, state)
            return
        if item_name in SAND and state["sandbags"] < 8:
            state["sandbags"] += 1
            self._consume_carried(player_id, item_name)
            self._persist_state(balloon_id, state)
            return
        if item_name == SHEARS and state["sandbags"] > 0:
            state["sandbags"] -= 1
            self._damage_carried(player_id, item_name)
            self._persist_state(balloon_id, state)
            return
        # Empty-hand interaction is reported as minecraft:air by the server event.
        if item_name in (None, "minecraft:air") and not self._riders(balloon_id):
            self._factory.CreateRide(balloon_id).SetRiderRideEntity(player_id, balloon_id, 0)
            state["litness"] = 5
            self._set_litness(balloon_id, state["litness"])
            self._persist_state(balloon_id, state)

    def _on_item_try_use(self, args):
        player_id = args.get("playerId")
        item_name = _item_name(args.get("itemDict"))
        if not player_id:
            return
        if item_name != TNT:
            return
        balloon_id = self._ridden_balloon(player_id)
        if not balloon_id:
            return
        pos = self._factory.CreatePos(balloon_id).GetPos()
        if not pos:
            return
        state = self._state(balloon_id)
        tnt_id = self.CreateEngineEntityByTypeStr(
            "minecraft:tnt", (pos[0], pos[1] + 1.0, pos[2]), (0, 0), int(state.get("dimension", 0))
        )
        if tnt_id:
            self._consume_carried(player_id, TNT)
            try:
                self._factory.CreateGame(self._level_id).SetTipMessage("Breezy: 已从热气球投放 TNT")
            except Exception:
                pass
        args["cancel"] = True

    def _on_balloon_control(self, args):
        player_id = args.get("__id__") or args.get("playerId")
        if not player_id:
            return
        move = args.get("move") or (0.0, 0.0)
        try:
            move_x = max(-1.0, min(1.0, float(move[0])))
            move_z = max(-1.0, min(1.0, float(move[1])))
        except (TypeError, ValueError, IndexError):
            move_x, move_z = 0.0, 0.0
        magnitude = math.sqrt(move_x * move_x + move_z * move_z)
        if magnitude > 1.0:
            move_x /= magnitude
            move_z /= magnitude
        self._balloon_controls[player_id] = {
            "move": (move_x, move_z),
            "forward": max(-1.0, min(1.0, float(args.get("forward", 0.0)))),
            "look_y": max(-1.0, min(1.0, float(args.get("look_y", 0.0)))),
            "up": bool(args.get("up")),
            "tick": self._tick,
        }

    def _on_item_use_on(self, args):
        item_name = _item_name(args.get("itemDict"))
        if item_name not in BALLOON_ITEMS:
            return
        player_id = args.get("entityId") or args.get("playerId")
        if not player_id:
            return
        x, y, z = args.get("x"), args.get("y"), args.get("z")
        if x is None or y is None or z is None:
            return
        args["ret"] = True
        face = int(args.get("face", 1))
        dimension_id = int(args.get("dimensionId", 0))
        # The same click can be reported more than once with a different face.
        # Face is therefore deliberately excluded from the idempotency key.
        placement_key = (int(x), int(y), int(z), dimension_id)
        offsets = {0: (0, -1, 0), 1: (0, 1, 0), 2: (0, 0, -1), 3: (0, 0, 1), 4: (-1, 0, 0), 5: (1, 0, 0)}
        ox, oy, oz = offsets.get(face, (0, 1, 0))
        spawn_pos = (x + 0.5 + ox, y + oy, z + 0.5 + oz)
        last_event = self._placement_last_event.get(player_id)
        if last_event is not None and last_event[0] == placement_key and self._tick - last_event[1] <= 20:
            # Keep extending the debounce window for a continuously repeated event.
            self._placement_last_event[player_id] = (placement_key, self._tick)
            return
        self._placement_last_event[player_id] = (placement_key, self._tick)
        # A second listener (for example, an old pack still enabled) can have
        # a different in-memory debounce table. Reject an already-existing
        # balloon at the target location before creating another one.
        if self._has_balloon_near(spawn_pos, dimension_id):
            return
        entity_id = self.CreateEngineEntityByTypeStr(BALLOON, spawn_pos, (0, 0), dimension_id)
        if entity_id:
            state = self._state(entity_id)
            color = BALLOON_COLOR_BY_ITEM.get(item_name)
            if color is not None:
                state["color"] = color
            user_data = (args.get("itemDict") or {}).get("userData") or {}
            if isinstance(user_data, dict) and isinstance(user_data.get("color"), int):
                state["color"] = max(0, min(15, int(user_data["color"])))
            self._factory.CreateEntityDefinitions(entity_id).SetVariant(state["color"])
            self._persist_state(entity_id, state)
            self._consume_carried(player_id, item_name)

    def _has_balloon_near(self, pos, dimension_id):
        try:
            x, y, z = [float(value) for value in pos]
            game = self._factory.CreateGame(self._level_id)
            entities = game.GetEntitiesInSquareArea(
                None,
                (x - 1.25, y - 0.75, z - 1.25),
                (x + 1.25, y + 0.75, z + 1.25),
                int(dimension_id),
            ) or []
        except Exception:
            return False
        for entity_id in entities:
            if entity_id in self._balloons:
                return True
            try:
                if self._factory.CreateEngineType(entity_id).GetEngineTypeStr() == BALLOON:
                    return True
            except Exception:
                pass
        return False


    def _on_damage(self, args):
        entity_id = args.get("entityId")
        if args.get("cause") == "fall" and self._ridden_balloon(entity_id):
            args["damage"] = 0.0
            args["knock"] = False
            return
        if entity_id not in self._balloons:
            return
        state = self._state(entity_id)
        state["damage"] = float(state.get("damage", 0.0)) + float(args.get("damage", 0.0))
        if state["damage"] >= 40.0 and not state.get("destroyed"):
            state["destroyed"] = True
            pos = self._factory.CreatePos(entity_id).GetPos()
            if pos:
                color = max(0, min(15, int(state.get("color", 1))))
                self.CreateEngineItemEntity({
                    "itemName": BALLOON_ITEM_BY_COLOR.get(color, BALLOON_ITEM),
                    "count": 1,
                    "auxValue": 0,
                    "userData": {"color": color}
                }, 0, pos)
            self._factory.CreateEntityEvent(entity_id).TriggerCustomEvent(entity_id, "breezy:destroy")
        self._persist_state(entity_id, state)

    def _on_tick(self, args=None):
        self._tick += 1
        if self._tick % 2 != 0:
            return
        for entity_id in list(self._balloons):
            try:
                self._tick_balloon(entity_id)
            except Exception:
                self._balloons.pop(entity_id, None)

    def _tick_balloon(self, entity_id):
        state = self._state(entity_id)
        pos = self._factory.CreatePos(entity_id).GetPos()
        if not pos:
            return
        litness = int(state.get("litness", 0))
        rider_id = self._first_rider(entity_id)
        control = self._balloon_controls.get(rider_id) if rider_id else None
        if rider_id:
            takeoff_y = self._takeoff_y.setdefault(entity_id, float(pos[1]))
        else:
            self._takeoff_y.pop(entity_id, None)
            takeoff_y = float(pos[1])
        if rider_id and litness <= 0:
            # Mounting automatically lights the burner; no ignition item is required.
            litness = 5
            state["litness"] = litness
            self._set_litness(entity_id, litness)
            self._persist_state(entity_id, state)
        if rider_id and litness > 0 and control is not None and self._tick - int(control.get("tick", 0)) <= 10:
            move_x, move_z = control.get("move", (0.0, 0.0))
            speed = 0.24
            airborne = float(pos[1]) >= takeoff_y + 1.0
            if not airborne:
                # Require one block of takeoff before horizontal flight is enabled.
                move_x, move_z = 0.0, 0.0
            if control.get("up"):
                vertical = 0.16
            elif float(control.get("forward", 0.0)) > 0.05 and float(control.get("look_y", 0.0)) < -0.25:
                # W while looking down performs a dive.
                vertical = -0.16
            elif float(control.get("forward", 0.0)) > 0.05 and float(control.get("look_y", 0.0)) > 0.25:
                # W while looking up performs a climb; space remains an explicit climb key.
                vertical = 0.16
            else:
                vertical = 0.0
            if float(pos[1]) <= takeoff_y and vertical < 0.0:
                vertical = 0.0
            motion = (move_x * speed, vertical, move_z * speed)
        else:
            # Balloons do not drift on their own; they keep their current position.
            motion = (0.0, 0.0, 0.0)
        self._factory.CreateActorMotion(entity_id).SetMotion(motion)
        defs = self._factory.CreateEntityDefinitions(entity_id)
        defs.SetVariant(int(state["color"]))
        defs.SetMarkVariant(int(state["litness"]))

    def _set_litness(self, entity_id, value):
        self._factory.CreateEntityDefinitions(entity_id).SetMarkVariant(int(max(0, min(5, value))))

    def _riders(self, entity_id):
        riders = self._factory.CreateRide(entity_id).GetRiders()
        return riders or []

    def _first_rider(self, entity_id):
        riders = self._riders(entity_id)
        if not riders:
            return None
        return self._rider_id(riders[0])

    def _rider_id(self, rider):
        if isinstance(rider, dict):
            return rider.get("entityId") or rider.get("id")
        return rider

    def _ridden_balloon(self, player_id):
        for balloon_id in self._balloons:
            for rider in self._riders(balloon_id):
                if self._rider_id(rider) == player_id:
                    return balloon_id
        return None

    def _consume_carried(self, player_id, item_name):
        if self._is_creative(player_id):
            return
        item_comp = self._factory.CreateItem(player_id)
        pos_type = serverApi.GetMinecraftEnum().ItemPosType.CARRIED
        current = item_comp.GetPlayerItem(pos_type, 0, True)
        if not current or _item_name(current) != item_name:
            return
        current["count"] = max(0, int(current.get("count", 1)) - 1)
        item_comp.SetEntityItem(pos_type, current if current["count"] > 0 else None, 0)

    def _damage_carried(self, player_id, item_name):
        if self._is_creative(player_id):
            return
        item_comp = self._factory.CreateItem(player_id)
        pos_type = serverApi.GetMinecraftEnum().ItemPosType.CARRIED
        current = item_comp.GetPlayerItem(pos_type, 0, True)
        if not current or _item_name(current) != item_name:
            return
        try:
            durability = int(item_comp.GetItemDurability(pos_type, 0)) + 1
            maximum = int(item_comp.GetItemMaxDurability(pos_type, 0, False))
            if maximum > 0 and durability >= maximum:
                item_comp.SetEntityItem(pos_type, None, 0)
            else:
                item_comp.SetItemDurability(pos_type, 0, durability)
        except Exception:
            pass

    def _is_creative(self, player_id):
        try:
            game = self._factory.CreateGame(self._level_id)
            game_type = game.GetPlayerGameType(player_id)
            return game_type == serverApi.GetMinecraftEnum().GameType.Creative
        except Exception:
            return False
