import streamlit as st
import re
from collections import defaultdict

# ---------- Parser ----------
def parse_datasheet_text(text):
    """
    Convert raw text into a nested dict:
    {
        "category_name": {
            "room_name": {
                "field1": "value1",
                "field2": "value2",
                ...
            },
            ...
        },
        ...
    }
    """
    lines = text.splitlines()
    categories = {}
    current_category = None
    current_room = None
    current_fields = {}
    current_field = None
    current_value = []

    # Patterns
    category_pattern = re.compile(r"^(\d+)\s+([A-Z\s&]+)$")  # e.g. "5 OPERATIONAL ROOMS"
    room_pattern = re.compile(r"^(\d+\.\d+)\s+(.+)$")       # e.g. "5.2 Passenger Service Centre"
    field_pattern = re.compile(r"^([A-Za-z][A-Za-z\s/&-]+)-")  # e.g. "Purpose-", "Abbreviated name-"

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Skip page headers/footers (common in the PDF)
        if line.startswith("Infrastructure Design") or line.startswith("Page ") or "Key Document" in line:
            continue

        # Check for category header
        cat_match = category_pattern.match(line)
        if cat_match and len(line.split()) <= 5:  # heuristic to avoid matching rooms
            # Save previous room if any
            if current_room and current_fields:
                categories.setdefault(current_category, {})[current_room] = current_fields
            # Start new category
            current_category = line
            current_room = None
            current_fields = {}
            current_field = None
            continue

        # Check for room header
        room_match = room_pattern.match(line)
        if room_match:
            # Save previous room
            if current_room and current_fields:
                categories.setdefault(current_category, {})[current_room] = current_fields
            # Start new room
            current_room = room_match.group(2)  # room name without number
            current_fields = {}
            current_field = None
            continue

        # Inside a room: detect fields
        field_match = field_pattern.match(line)
        if field_match and current_room:
            # Save previous field
            if current_field:
                current_fields[current_field] = "\n".join(current_value).strip()
            # Start new field
            current_field = field_match.group(1).strip()
            # The rest of the line after hyphen is the start of value
            value_part = line[len(field_match.group(0)):].strip()
            current_value = [value_part] if value_part else []
        elif current_field and current_room:
            # Continuation of current field
            current_value.append(line)

    # Don't forget the last room
    if current_room and current_fields:
        categories.setdefault(current_category, {})[current_room] = current_fields

    return categories

# ---------- Load data ----------
@st.cache_data
def load_data():
    with open("data.txt", "r", encoding="utf-8") as f:
        raw = f.read()
    return parse_datasheet_text(raw)

data = load_data()

# ---------- Streamlit UI ----------
st.set_page_config(page_title="MRT Station Room Datasheet Browser", layout="wide")
st.title("🚇 MRT Station Room Datasheet Browser")
st.markdown("Select a category and a room to view its details.")

# Category dropdown
categories = list(data.keys())
if not categories:
    st.error("No data found. Please check that 'data.txt' exists and is correctly formatted.")
    st.stop()

selected_category = st.selectbox("Choose a category", categories)

# Room dropdown
rooms = list(data[selected_category].keys())
selected_room = st.selectbox("Choose a room", rooms)

# Display room details
st.subheader(f"📄 {selected_room}")
room_data = data[selected_category][selected_room]

# Show as a nice table
if room_data:
    # Optionally reorder some fields to the top
    preferred_order = ["Abbreviated name", "Purpose", "Location", "Adjacent to", "Classification of Room",
                       "Approximate area", "Dimensions", "Height", "Lighting level", "Ventilation requirements",
                       "Power", "Acoustic requirements", "Communication requirements",
                       "Automatic Fire Protection System", "Security requirements", "Furniture and fittings",
                       "Doors", "Services crossing", "Finishes", "Remarks"]
    # Use a list of tuples for ordered display
    ordered_items = []
    for field in preferred_order:
        if field in room_data:
            ordered_items.append((field, room_data.pop(field)))
    # Add remaining fields
    ordered_items.extend(sorted(room_data.items()))

    for field, value in ordered_items:
        if value:
            st.markdown(f"**{field}**")
            st.markdown(value.replace("\n", "  \n"))  # preserve line breaks in markdown
            st.markdown("---")
else:
    st.info("No details available for this room.")