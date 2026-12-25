"""The REF1 corridor as a reusable kit. Runs along +X; windows on y = 0, door wall on y = 360 (faces -Y)."""
W, H, BAY = 360, 310, 360


def shell(L, bays, right, uvshift=0, rx=0):
    """right = kinds of consecutive 200 cm modules starting at rx: 'w' plain, 'd' door."""
    X1 = bays * BAY
    for i in range(bays):
        v = "ABC"[(i * 2 + uvshift) % 3]
        L.mesh(f"SM_Hos_WallWin_360_{v}", i * BAY, 0)
        L.mesh("SM_Hos_Sill_260", i * BAY, 0)
        L.mesh("SM_Hos_WindowSteel_260", i * BAY, 0)
        L.mesh("SM_Hos_WindowGlass_260", i * BAY, 0)
    for i in range(-(-X1 // 400)):
        L.mesh("SM_Hos_Floor_400", i * 400, -20)
        L.mesh("SM_Hos_Ceiling_400", i * 400, -20, H)
        if (i + 1) * 400 <= X1:
            L.mesh("SM_Hos_PipesCeil_400", (i + 1) * 400, W, H, 180)
    for i, k in enumerate(right):
        x = (i + 1) * 200 + rx
        v = "ABC"[(i * 2 + i // 3) % 3]
        L.mesh(f"SM_Hos_WallDoor_200_{v}" if k == "d" else f"SM_Hos_Wall_200_{v}", x, W, 0, 180)
