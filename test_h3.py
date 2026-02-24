import h3
from spatial_utils import get_h3_index, get_nearby_indices

def test_h3_utils():
    print("Testing H3 Utilities...")
    # Almaty coordinates
    lat, lng = 43.2389, 76.8897
    index = get_h3_index(lat, lng)
    print(f"Almaty H3 Index (res 9): {index}")
    assert index is not None
    
    # Check nearby indices
    nearby = get_nearby_indices(index, 1)
    print(f"Nearby indices (radius 1): {len(nearby)}")
    assert len(nearby) > 1
    assert index in nearby
    
    print("H3 Utilities Test Passed!")

if __name__ == "__main__":
    try:
        test_h3_utils()
    except Exception as e:
        print(f"Test Failed: {e}")
