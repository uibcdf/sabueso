export const sketcherAnnouncement = 'molsyssketcher-inspector-announcement';

export function announceSketcherSelection(message: string): boolean {
  return !document.dispatchEvent(new CustomEvent(sketcherAnnouncement, {
    detail: message,
    cancelable: true,
  }));
}
