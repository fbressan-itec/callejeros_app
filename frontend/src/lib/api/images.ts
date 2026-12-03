/** Peso máximo de una foto, igual que el back (`core/validators.py`). */
export const IMAGE_MAX_BYTES = 5 * 1024 * 1024;

export const ALLOWED_IMAGE_MIME_TYPES = new Set([
  "image/jpeg",
  "image/png",
  "image/webp",
]);

const ALLOWED_IMAGE_EXTENSIONS = /\.(jpe?g|png|webp)$/i;

export interface ImageErrorMessages {
  format: string;
  size: string;
}

/**
 * Revisa una foto antes de subirla: JPG, PNG o WEBP de hasta 5 MB.
 * Devuelve el mensaje de error o `null` si está bien.
 */
export function validateImageFile(
  file: File,
  messages: ImageErrorMessages,
): string | null {
  const hasAllowedType = file.type
    ? ALLOWED_IMAGE_MIME_TYPES.has(file.type.toLowerCase())
    : ALLOWED_IMAGE_EXTENSIONS.test(file.name);

  if (!hasAllowedType) return messages.format;
  if (file.size > IMAGE_MAX_BYTES) return messages.size;
  return null;
}
