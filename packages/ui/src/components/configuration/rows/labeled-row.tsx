import React from 'react';

export default function LabeledRow(props: {
    title: string;
    titlePrefix?: string;
    modified?: boolean;
    children: React.ReactNode;
}) {
    const { title, titlePrefix, modified, children } = props;

    return (
        <div className="relative flex shrink-0 gap-x-2">
            <label
                className={
                    'text-sm text-left w-[13.25rem] shrink-0 leading-tight font-semibold text-gray-700 flex flex-col items-start justify-center relative ' +
                    (titlePrefix === undefined ? 'h-9' : 'min-h-9')
                }
            >
                {titlePrefix !== undefined && <span className="opacity-50">{titlePrefix}</span>}
                {title}
                {modified && (
                    <span
                        className={
                            'text-xs font-normal text-blue-400 ' +
                            (titlePrefix === undefined ? 'absolute top-7' : '')
                        }
                    >
                        modified
                    </span>
                )}
            </label>
            <div className="flex-grow space-y-1 flex-col-left">{children}</div>
        </div>
    );
}
