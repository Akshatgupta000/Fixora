import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
    AlertTriangle,
    Check,
    CheckCircle2,
    HelpCircle,
    Lightbulb,
    Loader2,
    Megaphone,
    Send,
    ThumbsUp,
    AlertCircle,
} from 'lucide-react';
import { toast } from 'sonner';
import api from '@/services/api';
import ImageAttachmentField from '@/components/feedback/ImageAttachmentField';
import IndiaLocationPicker from '@/components/feedback/IndiaLocationPicker';
import type {
    FeedbackCategoryValue,
    FeedbackItem,
    ReportFormErrors,
    SelectedLocation,
} from '@/types/feedback';

interface CategoryOption {
    value: FeedbackCategoryValue;
    label: string;
    description: string;
    icon: React.ComponentType<{ className?: string }>;
}

const CATEGORY_OPTIONS: CategoryOption[] = [
    {
        value: 'problem',
        label: 'Public Issue',
        description: 'Broken roads, water leaks, power or streetlights',
        icon: AlertTriangle,
    },
    {
        value: 'complaint',
        label: 'Service Complaint',
        description: 'Sanitation, drainage, delays, or civic service gaps',
        icon: Megaphone,
    },
    {
        value: 'suggestion',
        label: 'Suggestion',
        description: 'Ideas to improve local infrastructure or services',
        icon: Lightbulb,
    },
    {
        value: 'question',
        label: 'Question',
        description: 'Ask authorities about civic plans or procedures',
        icon: HelpCircle,
    },
    {
        value: 'praise',
        label: 'Appreciation',
        description: 'Recognize good public work or resolved issues',
        icon: ThumbsUp,
    },
];

interface ReportProblemFormProps {
    onSuccess: (created: FeedbackItem) => void;
    onCancel: () => void;
}

export default function ReportProblemForm({ onSuccess, onCancel }: ReportProblemFormProps) {
    const [title, setTitle] = useState('');
    const [body, setBody] = useState('');
    const [feedbackType, setFeedbackType] = useState<FeedbackCategoryValue>('problem');
    const [urgencyLevel, setUrgencyLevel] = useState<'low' | 'medium' | 'high' | 'critical'>('medium');
    const [isPublic, setIsPublic] = useState(true);

    const [imageFile, setImageFile] = useState<File | null>(null);
    const [imagePreviewUrl, setImagePreviewUrl] = useState<string | null>(null);
    const [imageError, setImageError] = useState<string | undefined>(undefined);

    const [selectedLocation, setSelectedLocation] = useState<SelectedLocation | null>(null);
    const [manualLocationText, setManualLocationText] = useState('');

    const [touched, setTouched] = useState<{ title?: boolean; body?: boolean }>({});
    const [submittedOnce, setSubmittedOnce] = useState(false);
    const [submitting, setSubmitting] = useState(false);
    const [submitError, setSubmitError] = useState<string | null>(null);
    const [createdReport, setCreatedReport] = useState<FeedbackItem | null>(null);

    const validate = (): ReportFormErrors => {
        const errs: ReportFormErrors = {};
        if (!title.trim()) {
            errs.title = 'Please enter a short title for the problem.';
        } else if (title.trim().length > 255) {
            errs.title = 'Title must be 255 characters or fewer.';
        }
        if (!body.trim()) {
            errs.body = 'Please describe the problem so authorities can understand it.';
        } else if (body.trim().length < 10) {
            errs.body = 'Please provide at least 10 characters of detail.';
        }
        if (imageError) {
            errs.image = imageError;
        }
        return errs;
    };

    const errors = validate();
    const showTitleError = (touched.title || submittedOnce) && errors.title;
    const showBodyError = (touched.body || submittedOnce) && errors.body;

    const resetForm = () => {
        if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
        setTitle('');
        setBody('');
        setFeedbackType('problem');
        setUrgencyLevel('medium');
        setIsPublic(true);
        setImageFile(null);
        setImagePreviewUrl(null);
        setImageError(undefined);
        setSelectedLocation(null);
        setManualLocationText('');
        setTouched({});
        setSubmittedOnce(false);
        setSubmitError(null);
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (submitting) return;

        setSubmittedOnce(true);
        setSubmitError(null);

        const currentErrors = validate();
        if (Object.keys(currentErrors).length > 0) {
            toast.error('Please fix the highlighted fields before submitting.');
            return;
        }

        setSubmitting(true);
        try {
            const formData = new FormData();
            formData.append('title', title.trim());
            formData.append('body', body.trim());
            formData.append('feedback_type', feedbackType);
            formData.append('urgency_level', urgencyLevel);
            formData.append('is_public', String(isPublic));

            const locationLabel = (manualLocationText.trim() || selectedLocation?.label || '').slice(0, 255);
            if (locationLabel) {
                formData.append('location', locationLabel);
            }
            if (selectedLocation) {
                formData.append('latitude', String(selectedLocation.latitude));
                formData.append('longitude', String(selectedLocation.longitude));
                formData.append('address', selectedLocation.address.slice(0, 255));
            }
            if (imageFile) {
                formData.append('image', imageFile);
            }

            const { data } = await api.post<FeedbackItem>('/api/v1/feedback', formData);

            setCreatedReport(data);
            toast.success('Your report has been submitted successfully.');
            resetForm();
            onSuccess(data);
        } catch (err: unknown) {
            const axiosErr = err as { response?: { status?: number; data?: { detail?: unknown } } };
            const detail = axiosErr.response?.data?.detail;
            let message = 'Unable to submit your report right now. Please check your inputs and try again.';
            if (typeof detail === 'string' && detail.trim()) {
                message = detail;
            } else if (Array.isArray(detail) && detail.length > 0) {
                const msgs = detail
                    .map((item) => (item && typeof item === 'object' && 'msg' in item ? String((item as { msg: unknown }).msg) : ''))
                    .filter(Boolean);
                if (msgs.length > 0) {
                    message = msgs.join('; ');
                }
            }
            setSubmitError(message);
            toast.error(message);
        } finally {
            setSubmitting(false);
        }
    };

    return (
        <div className="bg-card border rounded-xl p-5 sm:p-6 shadow-sm space-y-6">
            <div className="flex flex-wrap items-start justify-between gap-3 border-b pb-4">
                <div>
                    <h2 className="text-lg font-semibold">Report a Problem</h2>
                    <p className="text-xs sm:text-sm text-muted-foreground">
                        Describe what needs attention, optionally attach a photo, and pinpoint the location in India.
                    </p>
                </div>
                <button
                    type="button"
                    onClick={onCancel}
                    className="text-xs px-3 py-1.5 rounded-md border hover:bg-muted transition-colors"
                >
                    Close
                </button>
            </div>

            {createdReport && (
                <div
                    role="status"
                    className="rounded-xl border border-emerald-200 dark:border-emerald-800 bg-emerald-50/70 dark:bg-emerald-950/30 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                    <div className="flex items-start gap-3">
                        <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0 mt-0.5" />
                        <div className="text-sm">
                            <p className="font-semibold text-emerald-900 dark:text-emerald-100">
                                Your report has been submitted successfully.
                            </p>
                            <p className="text-xs text-emerald-800 dark:text-emerald-200 mt-0.5">
                                Report ID: <span className="font-mono font-semibold">#{createdReport.id}</span>
                                {createdReport.tracking_code && (
                                    <>
                                        {' '}
                                        · Tracking Code:{' '}
                                        <span className="font-mono font-semibold">{createdReport.tracking_code}</span>
                                    </>
                                )}
                            </p>
                        </div>
                    </div>
                    <Link
                        to={`/feedback/${createdReport.id}`}
                        className="inline-flex items-center justify-center px-3 py-1.5 rounded-md bg-emerald-600 text-white text-xs font-medium hover:bg-emerald-700 transition-colors shrink-0"
                    >
                        View Report
                    </Link>
                </div>
            )}

            <form onSubmit={handleSubmit} noValidate className="space-y-6">
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                    {/* Left Column: 1. Problem details + 2. Image attachment */}
                    <div className="lg:col-span-7 space-y-6">
                        <section aria-labelledby="section-problem-details" className="space-y-4">
                            <div className="flex items-center gap-2">
                                <span className="w-6 h-6 rounded-full bg-primary text-primary-foreground text-xs font-semibold flex items-center justify-center">
                                    1
                                </span>
                                <h3 id="section-problem-details" className="text-sm font-semibold">
                                    Problem Details
                                </h3>
                            </div>

                            {/* Category cards */}
                            <div className="space-y-2">
                                <span className="block text-sm font-medium">
                                    Category <span className="text-destructive">*</span>
                                </span>
                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5" role="group" aria-label="Feedback category">
                                    {CATEGORY_OPTIONS.map((opt) => {
                                        const Icon = opt.icon;
                                        const selected = feedbackType === opt.value;
                                        return (
                                            <button
                                                key={opt.value}
                                                type="button"
                                                disabled={submitting}
                                                aria-pressed={selected}
                                                onClick={() => setFeedbackType(opt.value)}
                                                className={`text-left p-3 rounded-xl border transition-all flex items-start gap-3 focus:outline-none focus:ring-2 focus:ring-ring ${
                                                    selected
                                                        ? 'border-primary bg-primary/5 ring-1 ring-primary'
                                                        : 'border-border hover:border-primary/40 hover:bg-muted/40'
                                                }`}
                                            >
                                                <div
                                                    className={`p-2 rounded-lg shrink-0 ${
                                                        selected
                                                            ? 'bg-primary text-primary-foreground'
                                                            : 'bg-muted text-muted-foreground'
                                                    }`}
                                                >
                                                    <Icon className="h-4 w-4" />
                                                </div>
                                                <div className="min-w-0 flex-1">
                                                    <div className="flex items-center justify-between gap-2">
                                                        <span className="text-sm font-medium">{opt.label}</span>
                                                        {selected && (
                                                            <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-primary">
                                                                <Check className="h-3.5 w-3.5" />
                                                                Selected
                                                            </span>
                                                        )}
                                                    </div>
                                                    <p className="text-xs text-muted-foreground mt-0.5">{opt.description}</p>
                                                </div>
                                            </button>
                                        );
                                    })}
                                </div>
                            </div>

                            {/* Urgency Level */}
                            <div>
                                <label htmlFor="report-urgency" className="block text-sm font-medium mb-1">
                                    Urgency Level
                                </label>
                                <select
                                    id="report-urgency"
                                    disabled={submitting}
                                    value={urgencyLevel}
                                    onChange={(e) =>
                                        setUrgencyLevel(e.target.value as 'low' | 'medium' | 'high' | 'critical')
                                    }
                                    className="w-full border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                                >
                                    <option value="low">Low — Minor inconvenience, routine scheduling</option>
                                    <option value="medium">Medium — Standard civic issue needing attention</option>
                                    <option value="high">High — Significant disruption or safety concern</option>
                                    <option value="critical">Critical — Immediate hazard requiring urgent response</option>
                                </select>
                                <p className="text-xs text-muted-foreground mt-1">
                                    Select how urgently this issue affects safety or daily public services.
                                </p>
                            </div>

                            {/* Title */}
                            <div>
                                <label htmlFor="report-title" className="block text-sm font-medium mb-1">
                                    Title <span className="text-destructive">*</span>
                                </label>
                                <input
                                    id="report-title"
                                    type="text"
                                    required
                                    disabled={submitting}
                                    value={title}
                                    onBlur={() => setTouched((t) => ({ ...t, title: true }))}
                                    onChange={(e) => setTitle(e.target.value)}
                                    aria-invalid={Boolean(showTitleError)}
                                    aria-describedby={showTitleError ? 'report-title-error' : undefined}
                                    placeholder="Broken streetlight near the main road"
                                    className={`w-full border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring ${
                                        showTitleError ? 'border-destructive' : ''
                                    }`}
                                />
                                {showTitleError && (
                                    <p id="report-title-error" role="alert" className="text-xs text-destructive mt-1 flex items-center gap-1">
                                        <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                                        <span>{errors.title}</span>
                                    </p>
                                )}
                            </div>

                            {/* Description */}
                            <div>
                                <label htmlFor="report-body" className="block text-sm font-medium mb-1">
                                    Description <span className="text-destructive">*</span>
                                </label>
                                <textarea
                                    id="report-body"
                                    required
                                    rows={4}
                                    disabled={submitting}
                                    value={body}
                                    onBlur={() => setTouched((t) => ({ ...t, body: true }))}
                                    onChange={(e) => setBody(e.target.value)}
                                    aria-invalid={Boolean(showBodyError)}
                                    aria-describedby={showBodyError ? 'report-body-error' : undefined}
                                    placeholder="Explain what happened, where it happened, and how it affects people."
                                    className={`w-full border rounded-md px-3 py-2 text-sm bg-background focus:outline-none focus:ring-2 focus:ring-ring resize-y ${
                                        showBodyError ? 'border-destructive' : ''
                                    }`}
                                />
                                {showBodyError && (
                                    <p id="report-body-error" role="alert" className="text-xs text-destructive mt-1 flex items-center gap-1">
                                        <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                                        <span>{errors.body}</span>
                                    </p>
                                )}
                            </div>

                            {/* Public toggle */}
                            <div className="flex items-center gap-2 pt-1">
                                <input
                                    type="checkbox"
                                    id="report-is-public"
                                    disabled={submitting}
                                    checked={isPublic}
                                    onChange={(e) => setIsPublic(e.target.checked)}
                                    className="rounded border-border"
                                />
                                <label htmlFor="report-is-public" className="text-sm">
                                    Make this report visible on the public civic feed
                                </label>
                            </div>
                        </section>

                        {/* 2. Image attachment */}
                        <section aria-labelledby="section-image-attachment" className="pt-4 border-t space-y-3">
                            <div className="flex items-center gap-2">
                                <span className="w-6 h-6 rounded-full bg-primary text-primary-foreground text-xs font-semibold flex items-center justify-center">
                                    2
                                </span>
                                <h3 id="section-image-attachment" className="text-sm font-semibold">
                                    Photo Evidence
                                </h3>
                            </div>
                            <ImageAttachmentField
                                file={imageFile}
                                previewUrl={imagePreviewUrl}
                                error={imageError}
                                disabled={submitting}
                                onChange={(file, preview, err) => {
                                    setImageFile(file);
                                    setImagePreviewUrl(preview);
                                    setImageError(err);
                                }}
                            />
                        </section>
                    </div>

                    {/* Right Column: 3. Location selection */}
                    <div className="lg:col-span-5 space-y-4">
                        <div className="flex items-center gap-2">
                            <span className="w-6 h-6 rounded-full bg-primary text-primary-foreground text-xs font-semibold flex items-center justify-center">
                                3
                            </span>
                            <h3 className="text-sm font-semibold">Location Selection</h3>
                        </div>
                        <IndiaLocationPicker
                            selectedLocation={selectedLocation}
                            manualLocationText={manualLocationText}
                            disabled={submitting}
                            onSelectLocation={setSelectedLocation}
                            onManualLocationChange={setManualLocationText}
                        />
                    </div>
                </div>

                {/* 4. Review and submit */}
                <section aria-labelledby="section-review-submit" className="pt-4 border-t space-y-4">
                    <div className="flex items-center gap-2">
                        <span className="w-6 h-6 rounded-full bg-primary text-primary-foreground text-xs font-semibold flex items-center justify-center">
                            4
                        </span>
                        <h3 id="section-review-submit" className="text-sm font-semibold">
                            Review &amp; Submit
                        </h3>
                    </div>

                    <div className="rounded-xl bg-muted/30 border p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
                        <div>
                            <span className="text-muted-foreground block">Category</span>
                            <span className="font-medium capitalize">
                                {CATEGORY_OPTIONS.find((c) => c.value === feedbackType)?.label ?? feedbackType}
                            </span>
                        </div>
                        <div>
                            <span className="text-muted-foreground block">Title</span>
                            <span className="font-medium truncate block">{title.trim() || 'Not entered yet'}</span>
                        </div>
                        <div>
                            <span className="text-muted-foreground block">Photo</span>
                            <span className="font-medium truncate block">{imageFile ? imageFile.name : 'No photo attached'}</span>
                        </div>
                        <div>
                            <span className="text-muted-foreground block">Location</span>
                            <span className="font-medium truncate block">
                                {selectedLocation
                                    ? `${selectedLocation.label} (${selectedLocation.latitude.toFixed(3)}, ${selectedLocation.longitude.toFixed(3)})`
                                    : manualLocationText.trim() || 'Not specified'}
                            </span>
                        </div>
                    </div>

                    {submitError && (
                        <div role="alert" className="rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-destructive flex items-center gap-2">
                            <AlertCircle className="h-4 w-4 shrink-0" />
                            <span>{submitError}</span>
                        </div>
                    )}

                    <div className="flex flex-wrap items-center gap-3">
                        <button
                            type="submit"
                            disabled={submitting}
                            className="inline-flex items-center gap-2 bg-primary text-primary-foreground px-5 py-2.5 rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-50 transition-colors focus:outline-none focus:ring-2 focus:ring-ring"
                        >
                            {submitting ? (
                                <>
                                    <Loader2 className="h-4 w-4 animate-spin" />
                                    Submitting report…
                                </>
                            ) : (
                                <>
                                    <Send className="h-4 w-4" />
                                    Submit Report
                                </>
                            )}
                        </button>
                        <button
                            type="button"
                            disabled={submitting}
                            onClick={onCancel}
                            className="border px-4 py-2.5 rounded-md text-sm font-medium hover:bg-muted transition-colors disabled:opacity-50"
                        >
                            Cancel
                        </button>
                    </div>
                </section>
            </form>
        </div>
    );
}

