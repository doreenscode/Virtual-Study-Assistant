from pathlib import Path

try:
    from huggingface_hub import InferenceClient
except ImportError:
    InferenceClient = None


def _read_api_key():
    env_paths = (Path.cwd() / ".env", Path(__file__).resolve().with_name(".env"))
    for env_path in env_paths:
        try:
            api_key = env_path.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if api_key:
            return api_key
    return None


def _generate_motivation(subjects, progress):
    api_key = _read_api_key()
    if not api_key:
        print("Motivational message unavailable: no Hugging Face API key in .env.")
        return

    if InferenceClient is None:
        print("Motivational message unavailable: huggingface_hub is not installed.")
        return

    prompt = """
    I have to prepare for my {subjects} exams. I've completed {completeness:.2f}% of my curriculum. My motivation should be:
    """.format(
        subjects=",".join(subjects),
        completeness=progress,
    )

    try:
        client = InferenceClient(token=api_key)
        response = client.text_generation(
            prompt=prompt,
            model="TinyLlama/TinyLlama-1.1B-Chat-v1.0",
            temperature=0.01,
            max_new_tokens=50,
            seed=42,
            return_full_text=True,
        )
    except Exception:
        print("Motivational message could not be generated.")
        return

    print(response)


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

    while True:
        time_spent = input("Enter time spent studying: ")
        if time_spent.isdigit():
            break

    if total_time == 0:
        progress = 100.0
    else:
        progress = min(int(time_spent) / total_time * 100, 100.0)

    print(f"You have completed {progress:.2f}% of your planned study time.")
    _generate_motivation(subjects, progress)


if __name__ == "__main__":
    main()