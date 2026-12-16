// Release builds have no console window on Windows.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod commands;
mod hosts;
mod i18n;
mod keygen;
mod keys;
mod paths;
mod settings;
mod tray;
mod util;

fn main() {
    tauri::Builder::default()
        // Must be the first plugin: a second launch hands over to the running
        // instance instead of starting another tray icon.
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            tray::show_main(app);
        }))
        .plugin(tauri_plugin_clipboard_manager::init())
        .plugin(tauri_plugin_autostart::init(
            tauri_plugin_autostart::MacosLauncher::LaunchAgent,
            None,
        ))
        .invoke_handler(tauri::generate_handler![
            commands::list_keys,
            commands::read_key,
            commands::copy_public_key,
            commands::delete_key,
            commands::key_type_options,
            commands::generate_key,
            commands::list_hosts,
            commands::private_keys,
            commands::set_host_key,
            commands::add_host_mapping,
            commands::remove_host_mapping,
            commands::get_settings,
            commands::set_language,
            commands::set_autostart,
            commands::open_ssh_dir,
            commands::open_url,
            commands::refresh_all,
            commands::show_window
        ])
        .setup(|app| {
            let handle = app.handle().clone();
            settings::ensure_autostart(&handle);
            tray::create(&handle)?;
            // The window stays hidden on purpose: the app lives in the tray,
            // and a left click on the icon (or a second launch) opens it.
            Ok(())
        })
        .on_window_event(|window, event| {
            // Closing the window keeps the tray icon alive.
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                api.prevent_close();
                let _ = window.hide();
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running SSH Key Tray");
}
