import { useRef, useState } from 'react';
import { Camera, ImagePlus, RefreshCw, Trash2, AlertCircle } from 'lucide-react';

const MAX_SIZE_BYTES = 5 * 1024 * 1024; // 5 MB
const ALLOWED_MIME_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);
const ALLOWED_EXTENSIONS = /\.(jpe?g|png|webp)$/i;

interface ImageAttachmentFieldProps {
    file: File | null;
    previewUrl: string | null;
    error?: string;
    disabled?: boolean;
    onChange: (file: File | null, previewUrl: string | null, error?: string) => void;
}

function formatBytes(bytes: number): string {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function ImageAttachmentField({
    file,
    previewUrl,
    error,
    disabled = false,
    onChange,
}: ImageAttachmentFieldProps) {
    const inputRef = useRef<HTMLInputElement>(null);
    const [isDragging, setIsDragging] = useState(false);
    const [previewBroken, setPreviewBroken] = useState(false);

    const validateAndSelect = (selected: File | null) => {
        if (!selected) return;

        const validMime = ALLOWED_MIME_TYPES.has(selected.type.toLowerCase());
        const validExt = ALLOWED_EXTENSIONS.test(selected.name);
        if (!validMime || !validExt) {
            onChange(null, null, 'Unsupported file format. Please choose a JPG, JPEG, PNG, or WebP image.');
            return;
        }

        if (selected.size === 0) {
            onChange(null, null, 'The selected image file appears to be empty.');
            return;
        }

        if (selected.size > MAX_SIZE_BYTES) {
            onChange(null, null, 'Image is too large. Maximum allowed size is 5 MB.');
            return;
        }

        setPreviewBroken(false);
        const objectUrl = URL.createObjectURL(selected);
        onChange(selected, objectUrl, undefined);
    };

    const handleClear = () => {
        if (previewUrl) URL.revokeObjectURL(previewUrl);
        if (inputRef.current) inputRef.current.value = '';
        setPreviewBroken(false);
        onChange(null, null, undefined);
    };

    const openPicker = () => {
        if (!disabled) inputRef.current?.click();
    };

    return (
        <div className="space-y-2">
            <div className="flex items-center justify-between">
                <label htmlFor="report-image-input" className="block text-sm font-medium">
                    Photo Attachment <span className="text-muted-foreground font-normal">(Optional)</span>
                </label>
                <span className="text-xs text-muted-foreground">JPG, PNG, WebP · Max 5 MB</span>
            </div>
            <p className="text-xs text-muted-foreground">
                Add a photo of the problem area (optional). A picture can help authorities understand the issue faster.
            </p>

            <input
                ref={inputRef}
                id="report-image-input"
                type="file"
                accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp"
                disabled={disabled}
                onChange={(e) => {
                    const chosen = e.target.files?.[0] ?? null;
                    validateAndSelect(chosen);
                }}
                className="sr-only"
            />

            {!file ? (
                <div
                    role="button"
                    tabIndex={disabled ? -1 : 0}
                    aria-label="Upload an optional photo of the problem area"
                    aria-disabled={disabled}
                    onClick={openPicker}
                    onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                            e.preventDefault();
                            openPicker();
                        }
                    }}
                    onDragOver={(e) => {
                        e.preventDefault();
                        if (!disabled) setIsDragging(true);
                    }}
                    onDragLeave={() => setIsDragging(false)}
                    onDrop={(e) => {
                        e.preventDefault();
                        setIsDragging(false);
                        if (disabled) return;
                        const dropped = e.dataTransfer.files?.[0] ?? null;
                        validateAndSelect(dropped);
                    }}
                    className={`border-2 border-dashed rounded-xl p-6 text-center transition-colors cursor-pointer focus:outline-none focus:ring-2 focus:ring-ring ${
                        isDragging
                            ? 'border-primary bg-primary/5'
                            : error
                            ? 'border-destructive/60 bg-destructive/5'
                            : 'border-border hover:border-primary/50 hover:bg-muted/40'
                    } ${disabled ? 'opacity-60 cursor-not-allowed' : ''}`}
                >
                    <div className="flex flex-col items-center gap-2">
                        <div className="w-10 h-10 rounded-full bg-muted flex items-center justify-center">
                            <ImagePlus className="h-5 w-5 text-muted-foreground" />
                        </div>
                        <div className="text-sm font-medium">
                            Drag and drop a photo here, or <span className="text-primary underline">browse files</span>
                        </div>
                        <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                            <Camera className="h-3.5 w-3.5" />
                            <span>Works with desktop files and mobile camera</span>
                        </div>
                    </div>
                </div>
            ) : (
                <div className="border rounded-xl p-3 bg-muted/20 space-y-3">
                    <div className="relative rounded-lg overflow-hidden bg-muted/50 flex items-center justify-center max-h-64">
                        {previewUrl && !previewBroken ? (
                            <img
                                src={previewUrl}
                                alt={`Preview of ${file.name}`}
                                onError={() => setPreviewBroken(true)}
                                className="max-h-64 w-auto object-contain rounded-lg"
                            />
                        ) : (
                            <div className="py-10 px-4 text-center text-xs text-muted-foreground">
                                Preview unavailable for this image, but the file is ready to upload.
                            </div>
                        )}
                    </div>
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                        <div className="min-w-0">
                            <p className="font-medium truncate">{file.name}</p>
                            <p className="text-muted-foreground">{formatBytes(file.size)}</p>
                        </div>
                        <div className="flex items-center gap-2">
                            <button
                                type="button"
                                disabled={disabled}
                                onClick={openPicker}
                                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border bg-background hover:bg-muted font-medium transition-colors disabled:opacity-50"
                            >
                                <RefreshCw className="h-3.5 w-3.5" />
                                Replace
                            </button>
                            <button
                                type="button"
                                disabled={disabled}
                                onClick={handleClear}
                                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border border-destructive/30 text-destructive hover:bg-destructive/10 font-medium transition-colors disabled:opacity-50"
                            >
                                <Trash2 className="h-3.5 w-3.5" />
                                Remove
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {error && (
                <p role="alert" className="text-xs text-destructive flex items-center gap-1.5 mt-1">
                    <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                    <span>{error}</span>
                </p>
            )}
        </div>
    );
}

