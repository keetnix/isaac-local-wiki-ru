use std::{fs, path::PathBuf};
use tauri::Manager;

fn data_root(app: &tauri::AppHandle) -> Result<PathBuf, String> {
    let mut candidates: Vec<PathBuf> = Vec::new();

    if let Ok(exe_path) = std::env::current_exe() {
        if let Some(exe_dir) = exe_path.parent() {
            candidates.push(exe_dir.join("data"));
        }
    }

    if let Ok(resource_dir) = app.path().resource_dir() {
        candidates.push(resource_dir.join("data"));
    }

    if let Ok(cwd) = std::env::current_dir() {
        candidates.push(cwd.join("data"));
    }

    if cfg!(debug_assertions) {
        if let Ok(cwd) = std::env::current_dir() {
            candidates.push(cwd.join("data"));
        }
    }

    candidates
        .iter()
        .find(|path| path.exists())
        .cloned()
        .ok_or_else(|| {
            let checked = candidates
                .iter()
                .map(|path| path.to_string_lossy().to_string())
                .collect::<Vec<_>>()
                .join("; ");
            format!("Data directory was not found. Checked: {checked}")
        })
}

fn normalize_relative_path(relative_path: &str) -> Result<PathBuf, String> {
    let path = PathBuf::from(relative_path.replace('\\', "/"));
    if path.is_absolute() || path.components().any(|part| matches!(part, std::path::Component::ParentDir)) {
        return Err("Invalid data path".to_string());
    }
    Ok(path)
}

#[tauri::command]
fn read_data_file(app: tauri::AppHandle, relative_path: String) -> Result<String, String> {
    let relative = normalize_relative_path(&relative_path)?;
    let path = data_root(&app)?.join(relative);
    fs::read_to_string(path).map_err(|error| error.to_string())
}

#[tauri::command]
fn read_data_file_bytes(app: tauri::AppHandle, relative_path: String) -> Result<Vec<u8>, String> {
    let relative = normalize_relative_path(&relative_path)?;
    let path = data_root(&app)?.join(relative);
    fs::read(path).map_err(|error| error.to_string())
}

#[tauri::command]
fn resolve_data_file(app: tauri::AppHandle, relative_path: String) -> Result<String, String> {
    let relative = normalize_relative_path(&relative_path)?;
    let path = data_root(&app)?.join(relative);
    Ok(path.to_string_lossy().to_string())
}

#[tauri::command]
fn open_external_url(url: String) -> Result<(), String> {
    let url = url.trim();
    if !url.starts_with("https://") && !url.starts_with("http://") {
        return Err("Only http/https URLs can be opened".to_string());
    }

    #[cfg(target_os = "windows")]
    {
        std::process::Command::new("cmd")
            .args(["/C", "start", "", url])
            .spawn()
            .map_err(|error| error.to_string())?;
    }

    #[cfg(target_os = "macos")]
    {
        std::process::Command::new("open")
            .arg(url)
            .spawn()
            .map_err(|error| error.to_string())?;
    }

    #[cfg(all(unix, not(target_os = "macos")))]
    {
        std::process::Command::new("xdg-open")
            .arg(url)
            .spawn()
            .map_err(|error| error.to_string())?;
    }

    Ok(())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![
            read_data_file,
            read_data_file_bytes,
            resolve_data_file,
            open_external_url
        ])
        .run(tauri::generate_context!())
        .expect("error while running Isaac Local Wiki RU");
}

fn main() {
    run();
}
