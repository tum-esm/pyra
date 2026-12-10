import { configurationComponents, essentialComponents } from '../..';
import toast from 'react-hot-toast';
import * as dialog from '@tauri-apps/plugin-dialog';
import * as shell from '@tauri-apps/plugin-shell';

export default function ConfigElementText(props: {
    title: string;
    titlePrefix?: string;
    value: string | number;
    oldValue: string | number | undefined;
    setValue(v: string | number): void;
    disabled?: boolean;
    numeric?: boolean;
    postfix?: string;
    showSelector?: 'file' | 'directory';
}) {
    const { title, titlePrefix, value, oldValue, setValue, disabled, numeric, postfix, showSelector } =
        props;

    async function triggerSelection() {
        const result: any = await dialog.open({
            title: 'PYRA 5 UI',
            multiple: false,
            directory: showSelector === 'directory',
        });
        if (result !== null) {
            setValue(result);
        }
    }

    function parseNumericValue(v: string): string {
        const parsedValue = `${v}`.replace(/[^\d\.\+\-]/g, '');
        if (parsedValue === '') {
            return '0';
        }
        return parsedValue;
    }

    async function openDirectory() {
        if (typeof value === 'string') {
            let path: string;
            if (value.includes('\\')) {
                path = value.split('\\').slice(0, -1).join('\\');
            } else {
                path = value.split('/').slice(0, -1).join('/');
            }
            await shell.open(path).catch(() => toast.error('Could not open directory'));
        }
    }

    let hasBeenModified: boolean;
    if (numeric) {
        hasBeenModified = oldValue !== (typeof value === 'string' ? parseFloat(value) : value);
    } else {
        hasBeenModified = oldValue !== value;
    }

    return (
        <configurationComponents.LabeledRow
            title={title}
            titlePrefix={titlePrefix}
            modified={hasBeenModified}
        >
            <div className="relative w-full flex-row-center gap-x-1">
                <essentialComponents.TextInput
                    value={value.toString()}
                    setValue={(v) => setValue(numeric ? parseNumericValue(v) : v)}
                    postfix={postfix}
                />
                {showSelector && !disabled && (
                    <>
                        <essentialComponents.Button variant="white" onClick={triggerSelection}>
                            select
                        </essentialComponents.Button>
                        <essentialComponents.Button variant="white" onClick={openDirectory}>
                            show in explorer
                        </essentialComponents.Button>
                    </>
                )}
            </div>
            <essentialComponents.PreviousValue
                previousValue={
                    hasBeenModified ? (oldValue === undefined ? 'null' : `${oldValue}`) : undefined
                }
            />
        </configurationComponents.LabeledRow>
    );
}
