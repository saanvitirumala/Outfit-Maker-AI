def build_outfit(closet, mode):
    outfit = {}
    for garment in closet.search(mode=mode):
        if (
            garment.category in ("top", "bottom", "shoes")
            and garment.category not in outfit
        ):
            outfit[garment.category] = garment
    return outfit