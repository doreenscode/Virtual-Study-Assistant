def main():
    subjects = {}

    while True:
        subject = input("Enter subject name: ")
        if not subject:
            break

        while True:
            time_str = input(f"Enter time allocated for {subject}: ")
            if time_str.isdigit():
                subjects[subject] = int(time_str)
                break

    if not subjects:
        return

    total_time = sum(subjects.values())
    break_time = 15
    total_study_time = total_time + (total_time // 45 * break_time)

    print("\nYour study plan:")
    for subject, time in subjects.items():
        print(f"{subject}: {time} minutes")

    print(f"Total study time: {total_time} minutes")
    print(f"Total time including breaks: {total_study_time} minutes")

