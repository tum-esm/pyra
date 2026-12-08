import { configurationComponents, essentialComponents } from '../..';
import { useConfigStore } from '../../../utils/zustand-utils/config-zustand';
import { Button } from '../../ui/button';

export default function ConfigSectionAEMETEnclosure() {
    const { centralConfig, localConfig, setLocalConfigItem } = useConfigStore();

    const centralSectionConfig = centralConfig?.aemet_enclosure;
    const localSectionConfig = localConfig?.aemet_enclosure;

    function addDefault() {
        setLocalConfigItem('aemet_enclosure', { ...DEFAULT_AEMET_ENCLOSURE_CONFIG });
    }

    function setNull() {
        setLocalConfigItem('aemet_enclosure', null);
    }

    if (localSectionConfig === undefined || centralSectionConfig === undefined) {
        return <></>;
    }

    if (localSectionConfig === null) {
        return (
            <div className="relative space-y-2 text-sm flex-col-left">
                <Button onClick={addDefault}>set up now</Button>
                <essentialComponents.PreviousValue
                    previousValue={
                        centralSectionConfig !== null
                            ? JSON.stringify(centralSectionConfig)
                                  .replace(/":/g, '": ')
                                  .replace(/,"/g, ', "')
                            : undefined
                    }
                />
                {centralSectionConfig !== null && (
                    <div className="absolute -top-2.5 -left-1 w-1 h-[calc(100%+0.625rem)] -translate-x-2.5 bg-blue-300" />
                )}
            </div>
        );
    }

    return (
        <>
            <div>
                <Button onClick={setNull}>remove configuration</Button>
            </div>
            <configurationComponents.ConfigElementLine />
            <configurationComponents.ConfigElementText
                title="Datalogger IP"
                value={localSectionConfig.datalogger_ip}
                setValue={(v: string) => setLocalConfigItem('aemet_enclosure.datalogger_ip', v)}
                oldValue={
                    centralSectionConfig !== null ? centralSectionConfig.datalogger_ip : 'null'
                }
            />
            <configurationComponents.ConfigElementText
                title="Datalogger Port"
                value={localSectionConfig.datalogger_port}
                setValue={(v: any) => setLocalConfigItem('aemet_enclosure.datalogger_port', v)}
                oldValue={
                    centralSectionConfig !== null ? centralSectionConfig.datalogger_port : 'null'
                }
                numeric
            />
            <configurationComponents.ConfigElementText
                title="Datalogger Username"
                value={localSectionConfig.datalogger_username}
                setValue={(v: string) =>
                    setLocalConfigItem('aemet_enclosure.datalogger_username', v)
                }
                oldValue={
                    centralSectionConfig !== null
                        ? centralSectionConfig.datalogger_username
                        : 'null'
                }
            />
            <configurationComponents.ConfigElementText
                title="Datalogger Password"
                value={localSectionConfig.datalogger_password}
                setValue={(v: string) =>
                    setLocalConfigItem('aemet_enclosure.datalogger_password', v)
                }
                oldValue={
                    centralSectionConfig !== null
                        ? centralSectionConfig.datalogger_password
                        : 'null'
                }
            />
            <configurationComponents.ConfigElementLine />
            <configurationComponents.ConfigElementBooleanToggle
                title="Use EM27 Power Plug"
                value={localSectionConfig.use_em27_power_plug}
                setValue={(v: boolean) =>
                    setLocalConfigItem('aemet_enclosure.use_em27_power_plug', v)
                }
                oldValue={centralSectionConfig?.use_em27_power_plug === true}
            />
            <configurationComponents.ConfigElementNote>
                When enabling this power plug, PYRA turns off the power of the EM27/SUN whenever the
                sun elevation is below `config.general.min_sun_elevation`. The readings for this
                power plug are also written to the state and visible in the control tab.
            </configurationComponents.ConfigElementNote>
            <configurationComponents.ConfigElementLine />
            <configurationComponents.ConfigElementText
                title="EM27 Power Plug IP"
                value={localSectionConfig.em27_power_plug_ip}
                setValue={(v: string) =>
                    setLocalConfigItem('aemet_enclosure.em27_power_plug_ip', v)
                }
                oldValue={
                    centralSectionConfig !== null ? centralSectionConfig.em27_power_plug_ip : 'null'
                }
            />
            <configurationComponents.ConfigElementText
                title="EM27 Power Plug Port"
                value={localSectionConfig.em27_power_plug_port}
                setValue={(v: string) =>
                    setLocalConfigItem('aemet_enclosure.em27_power_plug_port', v)
                }
                oldValue={
                    centralSectionConfig !== null
                        ? centralSectionConfig.em27_power_plug_port
                        : 'null'
                }
                numeric
            />
            <configurationComponents.ConfigElementText
                title="EM27 Power Plug Username"
                value={localSectionConfig.em27_power_plug_username}
                setValue={(v: string) =>
                    setLocalConfigItem('aemet_enclosure.em27_power_plug_username', v)
                }
                oldValue={
                    centralSectionConfig !== null
                        ? centralSectionConfig.em27_power_plug_username
                        : 'null'
                }
            />
            <configurationComponents.ConfigElementText
                title="EM27 Power Plug Password"
                value={localSectionConfig.em27_power_plug_password}
                setValue={(v: string) =>
                    setLocalConfigItem('aemet_enclosure.em27_power_plug_password', v)
                }
                oldValue={
                    centralSectionConfig !== null
                        ? centralSectionConfig.em27_power_plug_password
                        : 'null'
                }
            />
            <configurationComponents.ConfigElementLine />
            <configurationComponents.ConfigElementBooleanToggle
                title="Connect to UPS"
                value={localSectionConfig.connect_to_ups}
                setValue={(v) => setLocalConfigItem('aemet_enclosure.connect_to_ups', v)}
                oldValue={centralSectionConfig?.connect_to_ups === true}
            />
            <configurationComponents.ConfigElementNote>
                When enabling the UPS connection, PYRA periodically reads the UPS status via SNMP
                and writes it to the state. These values are also visible in the control tab.
                Enabling this connection is required to enable to UPS shutdown logic configured
                below. PYRA never writes anything to the UPS, but only reads its registers.
            </configurationComponents.ConfigElementNote>
            <configurationComponents.ConfigElementLine />
            <configurationComponents.ConfigElementText
                title="UPS IP"
                value={localSectionConfig.ups_ip}
                setValue={(v) => setLocalConfigItem('aemet_enclosure.ups_ip', v)}
                oldValue={centralSectionConfig?.ups_ip}
            />
            <configurationComponents.ConfigElementText
                title="UPS SNMP Port"
                value={localSectionConfig.ups_port}
                setValue={(v) => setLocalConfigItem('aemet_enclosure.ups_port', v)}
                oldValue={centralSectionConfig?.ups_port}
                numeric
            />
            <configurationComponents.ConfigElementText
                title="UPS SNMP Username"
                value={localSectionConfig.ups_username}
                setValue={(v) => setLocalConfigItem('aemet_enclosure.ups_username', v)}
                oldValue={centralSectionConfig?.ups_username}
            />
            <configurationComponents.ConfigElementText
                title="UPS SNMP Password"
                value={localSectionConfig.ups_password}
                setValue={(v) => setLocalConfigItem('aemet_enclosure.ups_password', v)}
                oldValue={centralSectionConfig?.ups_password}
            />
            <configurationComponents.ConfigElementLine />
            <configurationComponents.ConfigElementBooleanToggle
                title="Use UPS Shutdown Logic"
                value={localSectionConfig.use_ups_shutdown_logic}
                setValue={(v) => setLocalConfigItem('aemet_enclosure.use_ups_shutdown_logic', v)}
                oldValue={centralSectionConfig?.use_ups_shutdown_logic === true}
            />
            <configurationComponents.ConfigElementNote>
                Only the selected UPS metrics affect measurements. Two consecutive readings below a
                shutdown threshold stop measurements; two consecutive readings above all selected
                resume thresholds allow measurements again, if other things like sun elevation,
                Helios, etc. agree as well. Values inbetween the two thresholds or missing values in
                keep the previous decision. A PYRA Core restart or disabling this logic resets this
                decision to allow measurements.
            </configurationComponents.ConfigElementNote>
            <configurationComponents.ConfigElementToggle
                title="UPS Threshold Metric"
                value={localSectionConfig.ups_threshold_metric}
                values={['charge', 'remaining-time', 'both']}
                setValue={(v) => setLocalConfigItem('aemet_enclosure.ups_threshold_metric', v)}
                oldValue={centralSectionConfig?.ups_threshold_metric ?? null}
            />
            <configurationComponents.ConfigElementLine />
            <configurationComponents.ConfigElementText
                title="UPS Shutdown Charge Threshold"
                value={localSectionConfig.ups_shutdown_charge_threshold}
                setValue={(v) =>
                    setLocalConfigItem('aemet_enclosure.ups_shutdown_charge_threshold', v)
                }
                oldValue={centralSectionConfig?.ups_shutdown_charge_threshold}
                numeric
                postfix="%"
            />
            <configurationComponents.ConfigElementText
                title="UPS Resume Charge Threshold"
                value={localSectionConfig.ups_resume_charge_threshold}
                setValue={(v) =>
                    setLocalConfigItem('aemet_enclosure.ups_resume_charge_threshold', v)
                }
                oldValue={centralSectionConfig?.ups_resume_charge_threshold}
                numeric
                postfix="%"
            />
            <configurationComponents.ConfigElementText
                title="UPS Shutdown Time Threshold"
                value={localSectionConfig.ups_shutdown_time_threshold}
                setValue={(v) =>
                    setLocalConfigItem('aemet_enclosure.ups_shutdown_time_threshold', v)
                }
                oldValue={centralSectionConfig?.ups_shutdown_time_threshold}
                numeric
                postfix="min"
            />
            <configurationComponents.ConfigElementText
                title="UPS Resume Time Threshold"
                value={localSectionConfig.ups_resume_time_threshold}
                setValue={(v) => setLocalConfigItem('aemet_enclosure.ups_resume_time_threshold', v)}
                oldValue={centralSectionConfig?.ups_resume_time_threshold}
                numeric
                postfix="min"
            />
        </>
    );
}
