#![cfg_attr(
    all(not(debug_assertions), target_os = "windows"),
    windows_subsystem = "windows"
)]

fn main() {
    let builder = tauri::Builder::default();

    // hide icon in windows title bar, but keep it in the taskbar
    #[cfg(windows)]
    let builder = builder.setup(|app| {
        use tauri::Manager;
        use windows::Win32::UI::Controls::{
            SetWindowThemeAttribute, WTA_NONCLIENT, WTA_OPTIONS, WTNCA_NODRAWICON,
        };

        if let Some(hwnd) = app
            .get_webview_window("main")
            .and_then(|window| window.hwnd().ok())
        {
            // Hide the caption artwork without changing the icon Windows uses for the taskbar.
            let options = WTA_OPTIONS {
                dwFlags: WTNCA_NODRAWICON,
                dwMask: WTNCA_NODRAWICON,
            };
            let result = unsafe {
                SetWindowThemeAttribute(
                    hwnd,
                    WTA_NONCLIENT,
                    std::ptr::from_ref(&options).cast(),
                    std::mem::size_of::<WTA_OPTIONS>() as u32,
                )
            };
            if let Err(error) = result {
                eprintln!("could not hide the Windows title bar icon: {error}");
            }
        }
        Ok(())
    });

    builder
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_fs::init())
        .plugin(tauri_plugin_shell::init())
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
