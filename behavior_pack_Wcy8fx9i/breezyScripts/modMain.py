# -*- coding: utf-8 -*-

from mod.common.mod import Mod
import mod.server.extraServerApi as serverApi
import mod.client.extraClientApi as clientApi


@Mod.Binding(name="BreezyNetEase", version="1.0.0")
class BreezyNetEaseMod(object):

    @Mod.InitServer()
    def server_init(self):
        item_comp = serverApi.GetEngineCompFactory().CreateItem(serverApi.GetLevelId())
        for event_name in (
            "PlayerDoInteractServerEvent",
            "PlayerInteractServerEvent",
            "ServerItemTryUseEvent",
            "ServerItemUseOnEvent",
        ):
            try:
                item_comp.GetUserDataInEvent(event_name)
            except Exception:
                pass
        serverApi.RegisterSystem(
            "BreezyNetEase",
            "BreezyServer",
            "breezyScripts.server.BreezyServerSystem"
        )

    @Mod.InitClient()
    def client_init(self):
        clientApi.RegisterSystem(
            "BreezyNetEase",
            "BreezyClient",
            "breezyScripts.client.BreezyClientSystem"
        )

    @Mod.DestroyServer()
    def server_destroy(self):
        pass

    @Mod.DestroyClient()
    def client_destroy(self):
        pass
