def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not intervals:
        return []
    
    # Check for reversed intervals and create a copy to avoid modifying input
    intervals_copy = []
    for start, end in intervals:
        if start > end:
            raise ValueError("Reversed interval detected")
        intervals_copy.append((start, end))
    
    # Sort intervals by start time
    intervals_copy.sort(key=lambda x: x[0])
    
    merged = [intervals_copy[0]]
    
    for current_start, current_end in intervals_copy[1:]:
        last_start, last_end = merged[-1]
        
        # Check if current interval overlaps or touches the last merged interval
        if current_start <= last_end:
            # Merge intervals by extending the end time
            merged[-1] = (last_start, max(last_end, current_end))
        else:
            # No overlap, add the current interval
            merged.append((current_start, current_end))
    
    return merged