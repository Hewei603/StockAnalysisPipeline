"""Embedded CSS/JS string constants for the static dashboard."""

DASHBOARD_CSS = """
body { font-family: 'Segoe UI', Arial, sans-serif; background: #f5f6fa; color: #222; margin: 0; padding: 0; }
.warning-banner { background: #d32f2f; color: #fff; text-align: center; padding: 12px 20px; font-size: 15px; font-weight: bold; letter-spacing: 0.5px; }
.container { max-width: 1100px; margin: 0 auto; padding: 24px 16px; }
h1 { color: #1565c0; margin-bottom: 4px; }
h2 { color: #1976d2; border-bottom: 2px solid #e3eafe; padding-bottom: 6px; margin-top: 32px; }
h3 { color: #333; margin-top: 20px; }
.meta-table, .summary-table { border-collapse: collapse; width: 100%; margin-bottom: 16px; }
.meta-table td, .meta-table th,
.summary-table td, .summary-table th { border: 1px solid #cfd8dc; padding: 7px 14px; font-size: 13px; }
.meta-table th, .summary-table th { background: #e8eaf6; font-weight: 600; }
.meta-table tr:nth-child(even), .summary-table tr:nth-child(even) { background: #f9fbff; }
.badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; margin: 1px; }
.badge-ok { background: #c8e6c9; color: #1b5e20; }
.badge-warn { background: #fff9c4; color: #f57f17; }
.badge-error { background: #ffcdd2; color: #b71c1c; }
.badge-mock { background: #e1bee7; color: #4a148c; }
.badge-replay { background: #ffe0b2; color: #e65100; }
.ticker-card { background: #fff; border: 1px solid #b0bec5; border-radius: 8px; padding: 16px 20px; margin-bottom: 16px; box-shadow: 0 1px 4px rgba(0,0,0,0.06); }
.ticker-card h3 { margin-top: 0; }
.evidence-ids { font-size: 11px; color: #607d8b; word-break: break-all; }
.block-list { color: #c62828; font-size: 12px; }
.warn-list { color: #ef6c00; font-size: 12px; }
.footer { margin-top: 48px; padding-top: 16px; border-top: 1px solid #ccc; color: #888; font-size: 12px; text-align: center; }
"""

DASHBOARD_JS = """
document.addEventListener('DOMContentLoaded', function() {
    // Highlight NO_TRADE rows
    document.querySelectorAll('.action-badge').forEach(function(el) {
        var action = el.textContent.trim();
        if (action === 'NO_TRADE') el.classList.add('badge-error');
        else if (action === 'WATCH') el.classList.add('badge-warn');
        else if (action === 'BUY' || action === 'ADD') el.classList.add('badge-ok');
        else el.classList.add('badge-mock');
    });
});
"""
