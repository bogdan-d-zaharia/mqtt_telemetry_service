def topic_matches_filter(topic: str, topic_filter: str) -> bool:
    """Return True if an MQTT topic matches a filter supporting '+' and '#' wildcards."""
    if topic == topic_filter:
        return True
    topic_parts = topic.split("/")
    filter_parts = topic_filter.split("/")

    for idx, f_part in enumerate(filter_parts):
        if f_part == "#":
            return True
        if idx >= len(topic_parts):
            return False
        if f_part != "+" and f_part != topic_parts[idx]:
            return False

    return len(topic_parts) == len(filter_parts)
