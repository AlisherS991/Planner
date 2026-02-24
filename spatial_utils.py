import h3

def get_h3_index(latitude, longitude, resolution=9):
    """
    Converts latitude and longitude to an H3 index.
    """
    if latitude is None or longitude is None:
        return None
    return h3.latlng_to_cell(latitude, longitude, resolution)

def get_nearby_indices(h3_index, distance_cells=1):
    """
    Returns a set of H3 indices within a given cell distance from the origin.
    """
    if not h3_index:
        return set()
    return h3.grid_disk(h3_index, distance_cells)

def h3_to_latlng(h3_index):
    """
    Converts an H3 index back to latitude and longitude.
    """
    if not h3_index:
        return None
    return h3.cell_to_latlng(h3_index)
