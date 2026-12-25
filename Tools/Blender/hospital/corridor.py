"""The REF1 corridor as a reusable kit. Runs along +X; windows on y = 0, door wall on y = 360 (faces -Y)."""
W, H, BAY = 360, 310, 360
WINSEQ, WALLSEQ = "ABDCADBCABCD", "BDACBADCABDC"        # texture order along the corridor, no neighbour repeats


def shell(L, bays, right, uvshift=0, rx=0, boarded=(), sky=0):
    """right = kinds of consecutive 200 cm modules starting at rx: 'w' plain, 'd' door."""
    X1 = bays * BAY
    for i in range(bays):
        v = WINSEQ[(i + uvshift) % len(WINSEQ)]
        L.mesh(f"SM_Hos_WallWin_360_{v}", i * BAY, 0)
        L.mesh("SM_Hos_Sill_260", i * BAY, 0)
        L.mesh("SM_Hos_WindowSteel_260", i * BAY, 0)
        if i in boarded:
            L.mesh("SM_Hos_WindowBoards_260", i * BAY, 0)
            if sky:                                 # what leaks through the gaps between the boards, just enough to read the wall opposite
                L.light("rect", i * BAY + 180, 8, 190, (-10, 90, 0), id=f"Light_BoardGaps_{i + 1:02d}", intensity=sky * .55, temperature=9500, color=[.62, .80, 1], specular=0, width=230, height=170, radius=600, shadows=False)
        elif sky:                                   # sky portal: cold diffuse light of the night sky, no hard shadow
            L.light("rect", i * BAY + 180, -14, 190, (-12, 90, 0), id=f"Light_WindowSky_{i + 1:02d}", intensity=sky * (1 if i < 5 else 2.2), temperature=9500, color=[.62, .80, 1], specular=0, width=250, height=180, radius=700)
    for i in range(-(-X1 // 400)):
        L.mesh("SM_Hos_Floor_400", i * 400, -20)
        L.mesh("SM_Hos_Ceiling_400", i * 400 + (400 if i % 2 else 0), 380 if i % 2 else -20, H, 180 if i % 2 else 0)
        if (i + 1) * 400 <= X1:
            L.mesh("SM_Hos_PipesCeil_400", (i + 1) * 400, W, H, 180)
    for i, k in enumerate(right):
        x = (i + 1) * 200 + rx
        t = "ABCD".index(WALLSEQ[(i // 2 + uvshift) % len(WALLSEQ)])
        v = "ABCDEFGH"[t * 2 + (1 - i % 2)]          # the wall is turned by 180 degrees, so the second half comes first
        L.mesh(f"SM_Hos_WallDoor_200_{v}" if k == "d" else f"SM_Hos_Wall_200_{v}", x, W, 0, 180)
