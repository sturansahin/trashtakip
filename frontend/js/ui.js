/**
 * Shared UI helpers.
 */
const UI = {
    refreshIcons(root = document) {
        if (window.lucide && typeof window.lucide.createIcons === 'function') {
            window.lucide.createIcons({
                attrs: {
                    'stroke-width': 1.8,
                    'aria-hidden': 'true'
                },
                root
            });
        }
    }
};

document.addEventListener('DOMContentLoaded', () => {
    UI.refreshIcons();
});
