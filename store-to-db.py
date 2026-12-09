from Database.account_repository import create_account
from Database.video_repository import save_video
from utils import (
    parse_file_name,
    generate_file_path,
    read_json
)


if __name__ == "__main__":
    file_name, _ = parse_file_name()

    meta_data_file_path = generate_file_path(
        "output-results",
        f"{file_name}/metadata.json"
    )
    recommendations_file_path = generate_file_path(
        "output-results",
        f"{file_name}/result.json"
    )
    external_meta_data_file_path = generate_file_path(
        "output-results",
        f"{file_name}/external_meta_data.json"
    )

    account_data = read_json(meta_data_file_path)
    recommendations = read_json(recommendations_file_path)
    external_meta_data = read_json(external_meta_data_file_path)

    account_id = create_account(account_data)
    video_id = save_video(
        account_id,
        account_data,
        recommendations,
        external_meta_data
    )

    print(account_id)



