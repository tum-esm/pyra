export namespace customTypes {
    export type reduxStateConfig = {
        central: config | undefined;
        local: config | undefined;
        isDiffering: boolean | undefined;
        errorMessage: string | undefined;
    };
    export type reduxState = {
        config: reduxStateConfig;
    };
    export type intArray3 = [number, number, number];
    export type intArray4 = [number, number, number, number];

    export type configSectionKey =
        | 'general'
        | 'opus'
        | 'camtracker'
        | 'error_email'
        | 'measurement_triggers'
        | 'tum_enclosure'
        | 'aemet_enclosure'
        | 'helios'
        | 'upload';
    export type config = {
        general: {
            version: '5.0.0-beta.3';
            seconds_per_core_iteration: number;
            test_mode: boolean;
            station_id: string;
            min_sun_elevation: number;
        };
        opus: {
            em27_ip: string;
            executable_path: string;
            experiment_path: string;
            macro_path: string;
            username: string;
            password: string;
            automatic_peak_positioning: boolean;
            automatic_peak_positioning_dcmin: number;
            interferogram_path: string;
        };
        camtracker: {
            config_path: string;
            executable_path: string;
            working_directory_path: string;
            learn_az_elev_path: string;
            sun_intensity_path: string;
            motor_offset_threshold: number;
        };
        error_email: {
            sender_address: string;
            sender_password: string;
            notify_recipients: boolean;
            recipients: string;
            exception_patience: {
                'cover-did-not-open': number;
                'cover-did-not-close': number;
                'storage-error': number;
                'low-energy-error': number;
                'pyra-core-crashed': number;
                'tum-enclosure-plc-connection-error': number;
                'tum-enclosure-rain-detected-cover-not-closed': number;
                'tum-enclosure-plc-reset-failed': number;
                'tum-enclosure-plc-error': number;
                'aemet-enclosure-datalogger-error': number;
                'aemet-enclosure-averia-fault': number;
                'camtracker-configuration-error': number;
                'helios-camera-error': number;
                'opus-connection-error': number;
                'em27-connection-error': number;
                'lock-timeout-error': number;
            };
        };
        measurement_decision: {
            mode: 'automatic' | 'manual' | 'cli';
            manual_decision_result: boolean;
            cli_decision_result: boolean;
        };
        measurement_triggers: {
            consider_time: boolean;
            consider_sun_elevation: boolean;
            consider_helios: boolean;
            start_time: { hour: number; minute: number; second: number };
            stop_time: { hour: number; minute: number; second: number };
            min_sun_elevation: number;
            shutdown_grace_period: number;
        };
        tum_enclosure: null | {
            ip: string;
            version: number;
            controlled_by_user: boolean;
        };
        aemet_enclosure: null | {
            datalogger_ip: string;
            datalogger_port: number;
            datalogger_username: string;
            datalogger_password: string;
            em27_power_plug_ip: string;
            em27_power_plug_port: number;
            em27_power_plug_username: string;
            em27_power_plug_password: string;
            ups_ip: string;
            ups_port: number;
            ups_username: string;
            ups_password: string;
            ups_shutdown_threshold_battery_percent: number;
            ups_shutdown_threshold_remaining_time_minutes: number;
            use_em27_power_plug: boolean;
            connect_to_ups: boolean;
            use_ups_shutdown_logic: boolean;
            controlled_by_user: boolean;
        };
        helios: null | {
            camera_id: number;
            evaluation_size: number;
            seconds_per_interval: number;
            edge_detection_threshold: number;
            save_images: boolean;
        };
        upload: null | {
            host: string;
            user: string;
            password: string;
            upload_ifgs: boolean;
            src_directory_ifgs: string;
            dst_directory_ifgs: string;
            remove_src_ifgs_after_upload: boolean;
            upload_helios: boolean;
            dst_directory_helios: string;
            remove_src_helios_after_upload: boolean;
        };
    };

    // I have not found a more elegant way yet to generate a partialConfig type
    export type partialConfig = {
        general?: {
            version?: '5.0.0-beta.3';
            seconds_per_core_iteration?: number;
            test_mode?: boolean;
            station_id?: string;
            min_sun_elevation?: number;
        };
        opus?: {
            em27_ip?: string;
            executable_path?: string;
            experiment_path?: string;
            macro_path?: string;
            username?: string;
            password?: string;
            automatic_peak_positioning?: boolean;
            automatic_peak_positioning_dcmin?: number;
            interferogram_path?: string;
        };
        camtracker?: {
            config_path?: string;
            executable_path?: string;
            working_directory_path?: string;
            learn_az_elev_path?: string;
            sun_intensity_path?: string;
            motor_offset_threshold?: number;
        };
        error_email?: {
            sender_address?: string;
            sender_password?: string;
            notify_recipients?: boolean;
            recipients?: string;
            exception_patience?: {
                'cover-did-not-open'?: number;
                'cover-did-not-close'?: number;
                'storage-error'?: number;
                'low-energy-error'?: number;
                'pyra-core-crashed'?: number;
                'tum-enclosure-plc-connection-error'?: number;
                'tum-enclosure-rain-detected-cover-not-closed'?: number;
                'tum-enclosure-plc-reset-failed'?: number;
                'tum-enclosure-plc-error'?: number;
                'aemet-enclosure-datalogger-error'?: number;
                'aemet-enclosure-averia-fault'?: number;
                'camtracker-configuration-error'?: number;
                'helios-camera-error'?: number;
                'opus-connection-error'?: number;
                'em27-connection-error'?: number;
                'lock-timeout-error'?: number;
            };
        };
        measurement_decision?: {
            mode?: 'automatic' | 'manual' | 'cli';
            manual_decision_result?: boolean;
            cli_decision_result?: boolean;
        };
        measurement_triggers?: {
            consider_time?: boolean;
            consider_sun_elevation?: boolean;
            consider_helios?: boolean;
            start_time?: { hour?: number; minute?: number; second?: number };
            stop_time?: { hour?: number; minute?: number; second?: number };
            min_sun_elevation?: number;
            shutdown_grace_period?: number;
        };
        tum_enclosure?: null | {
            ip?: string;
            version?: number;
            controlled_by_user?: boolean;
        };
        aemet_enclosure?: null | {
            datalogger_ip?: string;
            datalogger_port?: number;
            datalogger_username?: string;
            datalogger_password?: string;
            em27_power_plug_ip?: string;
            em27_power_plug_port?: number;
            em27_power_plug_username?: string;
            em27_power_plug_password?: string;
            ups_ip?: string;
            ups_port?: number;
            ups_username?: string;
            ups_password?: string;
            ups_shutdown_threshold_battery_percent?: number;
            ups_shutdown_threshold_remaining_time_minutes?: number;
            use_em27_power_plug?: boolean;
            connect_to_ups?: boolean;
            use_ups_shutdown_logic?: boolean;
            controlled_by_user?: boolean;
        };
        helios?: null | {
            camera_id?: number;
            evaluation_size?: number;
            seconds_per_interval?: number;
            edge_detection_threshold?: number;
            save_images?: boolean;
        };
        upload?: null | {
            host?: string;
            user?: string;
            password?: string;
            upload_ifgs?: boolean;
            src_directory_ifgs?: string;
            dst_directory_ifgs?: string;
            remove_src_ifgs_after_upload?: boolean;
            upload_helios?: boolean;
            dst_directory_helios?: string;
            remove_src_helios_after_upload?: boolean;
        };
    };
}
