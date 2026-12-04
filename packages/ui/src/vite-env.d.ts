/// <reference types="vite/client" />

declare const APP_VERSION: string;
declare const DEFAULT_AEMET_ENCLOSURE_CONFIG: NonNullable<
    import('./utils/zustand-utils/config-zustand').Config['aemet_enclosure']
>;
declare const DEFAULT_TUM_ENCLOSURE_CONFIG: NonNullable<
    import('./utils/zustand-utils/config-zustand').Config['tum_enclosure']
>;
declare const DEFAULT_HELIOS_CONFIG: NonNullable<
    import('./utils/zustand-utils/config-zustand').Config['helios']
>;
declare const DEFAULT_UPLOAD_CONFIG: NonNullable<
    import('./utils/zustand-utils/config-zustand').Config['upload']
>;
