from closet import Closet, Garment


# Run the four-garment demonstration previously in closet.py.
if __name__ == "__main__":
    closet = Closet()
    closet.add(Garment("Blue denim jacket", "jacket", "blue", "fall"))
    closet.add(Garment("Black jeans", "bottom", "black", "fall"))
    closet.add(Garment("Red sneakers", "shoes", "red", "summer"))
    closet.add(Garment("Blue scarf", "accessory", "blue", "winter"))

    print("Blue garments:")
    for garment in closet.search(color="Blue"):
        print(garment)

    print("Fall jackets:")
    for garment in closet.search(category="JACKET", season="Fall"):
        print(garment)
