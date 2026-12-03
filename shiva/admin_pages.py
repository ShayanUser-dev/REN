"""Private administration page composition."""
from __future__ import annotations

from typing import Any, Mapping

from . import forms, pages, views as v

e = forms.e


def login(request, enabled: bool, errors: Mapping[str, str] | None = None) -> str:
    errors = errors or {}
    disabled = "" if enabled else '<div class="notice notice--error" role="status"><span class="notice__label">Configuration required</span><p>Set ADMIN_PASSWORD_HASH (preferred) or ADMIN_PASSWORD in the environment before enabling administration.</p></div>'
    body = f"""<section class="admin-login"><div class="admin-login__card">{disabled}
<span class="eyebrow">Private administration</span><h1>Administrator sign in</h1>
<p>Use the operator-configured credential. No default password is provided.</p>
<form class="form" action="/admin/login" method="post">{v.form_protection()}
{v.input_field('password', 'Administrator password', field_type='password', errors=errors, required=True, autocomplete='current-password')}
<button class="button button--primary" type="submit"{'' if enabled else ' disabled'}>Sign in</button></form>
<p class="legal-note">Sessions are hashed, expire automatically, and require a CSRF token for every administrative change.</p></div></section>"""
    return v.layout(
        request,
        title="Administrator Sign In — SHIVA HAIR COMPANY",
        description="Private administrator sign in for SHIVA HAIR COMPANY.",
        body=body,
        page_class="page--admin-login",
        noindex=True,
    )


def overview(request, session, stats: Mapping[str, int], recent_listings, recent_inquiries) -> str:
    cards = "".join(
        [
            v.stat_card("Approved listings", stats["approved"], "Visible in the public marketplace"),
            v.stat_card("Pending review", stats["pending"], "Awaiting moderation"),
            v.stat_card("Rejected / removed", stats["rejected"] + stats["removed"], "Not public"),
            v.stat_card("Inquiries", stats["inquiries"], "All recorded enquiries"),
            v.stat_card("Open reports", stats["open_reports"], "Require review"),
            v.stat_card("Seller photographs", stats["photos"], "Stored locally"),
        ]
    )
    listing_rows = "".join(
        f'<tr><td><a href="/admin/listings/{e(v.rget(row, "id"))}">{e(v.rget(row, "title"))}</a></td><td>{v.status_badge(v.rget(row, "status"))}</td><td>{e(forms.format_date(v.rget(row, "created_at")))}</td></tr>'
        for row in recent_listings
    ) or '<tr><td colspan="3">No listings submitted.</td></tr>'
    inquiry_rows = "".join(
        f'<tr><td>{e(v.rget(row, "sender_name"))}</td><td>{e(v.rget(row, "kind"))}</td><td>{v.status_badge(v.rget(row, "status", "new"))}</td><td>{e(forms.format_date(v.rget(row, "created_at")))}</td></tr>'
        for row in recent_inquiries
    ) or '<tr><td colspan="4">No inquiries recorded.</td></tr>'
    body = f"""<div class="stat-grid">{cards}</div>
<div class="admin-columns"><section class="admin-card"><span class="eyebrow">Recent submissions</span><h2>Listings</h2>{v.simple_table(['Title', 'Status', 'Submitted'], [listing_rows])}<a class="text-link" href="/admin/listings">Open moderation queue</a></section>
<section class="admin-card"><span class="eyebrow">Recent activity</span><h2>Inquiries</h2>{v.simple_table(['Sender', 'Type', 'Status', 'Date'], [inquiry_rows])}<a class="text-link" href="/admin/inquiries">Manage inquiries</a></section></div>
<section class="admin-card"><span class="eyebrow">Reminder</span><h2>Review standard</h2><p>Approval is a completeness and policy review. It is not independent authentication of hair origin, condition, ownership, or seller identity. Independent verification requires real evidence and must never be applied automatically.</p></section>"""
    return v.admin_layout(request, title="Overview", body=body, session=session, active="overview")


def listings(request, session, rows, labels: Mapping[str, Mapping[str, str]], current_status: str) -> str:
    tabs = "".join(
        f'<a class="admin-tab{"" if status != current_status else " is-active"}" href="/admin/listings?status={e(status)}"{"" if status != current_status else " aria-current=\"page\""}>{e(label)}</a>'
        for status, label in [("all", "All"), ("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected"), ("removed", "Removed")]
    )
    rendered = []
    for row in rows:
        listing_id = v.rget(row, "id")
        action = f"/admin/listings/{e(listing_id)}/status"
        rendered.append(
            f'<tr><td><a href="/admin/listings/{e(listing_id)}">{e(v.rget(row, "title"))}</a><p class="table-note">{e(v.cat_label(labels, "hair_type", v.rget(row, "hair_type")))} · {e(v.rget(row, "length_cm"))} cm · {e(forms.format_weight(v.rget(row, "weight_grams")))}</p></td>'
            f'<td>{e(forms.choices(forms.SELLER_TYPES, v.rget(row, "seller_type")))}<p class="table-note">{e(v.rget(row, "seller_country"))}</p></td>'
            f'<td>{v.status_badge(v.rget(row, "status"))}<p class="table-note">{e(forms.format_date(v.rget(row, "created_at")))}</p></td>'
            f'<td>{e(v.rget(row, "verification_status", "not_verified").replace("_", " "))}</td>'
            f'<td class="admin-actions"><a class="button button--small button--outline" href="/admin/listings/{e(listing_id)}">Edit</a>'
            f'<form action="{action}" method="post">{v.csrf_hidden(session)}<label class="sr-only" for="status-{e(listing_id)}">Set status</label><select id="status-{e(listing_id)}" name="status">'
            '<option value="pending">Pending</option><option value="approved">Approve</option><option value="rejected">Reject</option><option value="removed">Remove</option></select>'
            '<button class="button button--small button--dark" type="submit">Apply</button></form></td></tr>'
        )
    table = v.simple_table(
        ["Listing", "Seller", "Status", "Verification", "Actions"],
        rendered,
    ) if rendered else '<div class="admin-empty">No listings match this moderation view.</div>'
    body = f'<div class="admin-tabs">{tabs}</div><section class="admin-card"><h2>Moderation queue</h2>{table}<p class="legal-note">Removing a listing hides it from public pages while retaining a moderation record.</p></section>'
    return v.admin_layout(request, title="Listings", body=body, session=session, active="listings")


def listing_edit(request, session, row, values, errors, options, photo_rows, reports) -> str:
    listing_id = v.rget(row, "id")
    status_form = f"""<section class="admin-card admin-card--moderation"><span class="eyebrow">Quick moderation</span><h2>Publication decision</h2>
<form class="inline-form" action="/admin/listings/{e(listing_id)}/status" method="post">{v.csrf_hidden(session)}
<label>Decision <select name="status"><option value="approved">Approve</option><option value="rejected">Reject</option><option value="removed">Remove</option><option value="pending">Return to pending</option></select></label>
<label>Moderation note <input type="text" name="review_note" value="{e(v.rget(row, 'review_note'))}"></label>
<button class="button button--primary button--small" type="submit">Save decision</button></form>
<p>Current status: {v.status_badge(v.rget(row, 'status'))}</p></section>"""
    report_note = f'<p class="legal-note">{len(reports)} report(s) are associated with this listing.</p>' if reports else ""
    form_body = pages.listing_form_html(
        action=f"/admin/listings/{e(listing_id)}",
        values=values,
        errors=errors,
        options=options,
        mode="admin",
        session=session,
        photo_rows=photo_rows,
        verification=True,
    )
    body = status_form + report_note + form_body
    return v.admin_layout(request, title="Edit Listing", body=body, session=session, active="listings")


def inquiries(request, session, rows) -> str:
    rendered = []
    for row in rows:
        inquiry_id = v.rget(row, "id")
        subject = v.rget(row, "subject") or v.rget(row, "kind")
        rendered.append(
            f'<tr><td><strong>{e(subject)}</strong><p class="table-note">{e(forms.excerpt(v.rget(row, "message"), 180))}</p></td>'
            f'<td>{e(v.rget(row, "sender_name"))}<p class="table-note">{e(v.rget(row, "sender_email"))}</p></td>'
            f'<td>{e(v.rget(row, "kind"))}<p class="table-note">{e(forms.format_date(v.rget(row, "created_at")))}</p></td>'
            f'<td><form class="inline-form" action="/admin/inquiries/{e(inquiry_id)}/status" method="post">{v.csrf_hidden(session)}'
            '<label class="sr-only" for="inquiry-status-' + e(inquiry_id) + '">Status</label>'
            f'<select id="inquiry-status-{e(inquiry_id)}" name="status"><option value="new">New</option><option value="read">Read</option><option value="resolved">Resolved</option><option value="spam">Spam</option></select>'
            f'<button class="button button--small button--dark" type="submit">Update</button></form>{v.status_badge(v.rget(row, "status", "new"))}</td></tr>'
        )
    table = v.simple_table(["Enquiry", "Sender", "Type / date", "Status"], rendered) if rendered else '<div class="admin-empty">No inquiries recorded.</div>'
    body = f'<section class="admin-card"><h2>All recorded inquiries</h2>{table}<p class="legal-note">Contact form records are private. Buyer email addresses are shown here only after the buyer consented to a direct reply.</p></section>'
    return v.admin_layout(request, title="Inquiries", body=body, session=session, active="inquiries")


def reports(request, session, rows) -> str:
    rendered = []
    for row in rows:
        report_id = v.rget(row, "id")
        listing_id = v.rget(row, "listing_id")
        rendered.append(
            f'<tr><td><a href="/listing/{e(listing_id)}">{e(v.rget(row, "listing_title", "Listing"))}</a><p class="table-note">{e(listing_id)}</p></td>'
            f'<td>{e(forms.choices(forms.REPORT_REASONS, v.rget(row, "reason")))}<p class="table-note">{e(forms.excerpt(v.rget(row, "details"), 220))}</p></td>'
            f'<td>{e(v.rget(row, "reporter_email") or "Anonymous")}<p class="table-note">{e(forms.format_date(v.rget(row, "created_at")))}</p></td>'
            f'<td><form class="inline-form" action="/admin/reports/{e(report_id)}/status" method="post">{v.csrf_hidden(session)}'
            f'<label class="sr-only" for="report-status-{e(report_id)}">Status</label><select id="report-status-{e(report_id)}" name="status"><option value="new">New</option><option value="reviewed">Reviewed</option><option value="resolved">Resolved</option><option value="dismissed">Dismissed</option></select>'
            f'<button class="button button--small button--dark" type="submit">Update</button></form>{v.status_badge(v.rget(row, "status", "new"))}</td></tr>'
        )
    table = v.simple_table(["Listing", "Reason / details", "Reporter", "Status"], rendered) if rendered else '<div class="admin-empty">No suspicious-listing reports.</div>'
    body = f'<section class="admin-card"><h2>Report moderation</h2>{table}</section>'
    return v.admin_layout(request, title="Reports", body=body, session=session, active="reports")


def categories(request, session, rows, values, errors) -> str:
    def val(name: str) -> str:
        return str(values.get(name, "") or "")

    add_form = f"""<section class="admin-card"><span class="eyebrow">Add option</span><h2>New category</h2>
<form class="form" action="/admin/categories/add" method="post">{v.csrf_hidden(session)}<div class="form-grid">
{v.select_field('kind', 'Category type', [('hair_type','Hair Type'),('origin','Hair Origin'),('color','Colour')], val('kind'), errors=errors, required=True, placeholder='Select')}
{v.input_field('label', 'Public label', val('label'), errors=errors, required=True)}
{v.input_field('slug', 'URL slug (optional)', val('slug'), errors=errors)}
{v.input_field('sort_order', 'Sort order', val('sort_order') or '100', field_type='number', errors=errors, attributes='min="0" max="9999"')}
</div><button class="button button--primary button--small" type="submit">Add category</button></form></section>"""

    table_rows = []
    for row in rows:
        cat_id = v.rget(row, "id")
        kind = v.rget(row, "kind")
        label = v.rget(row, "label")
        prefix = f"cat-{cat_id}"
        system = bool(v.rget(row, "is_system"))
        delete = (
            '<span class="table-note">System</span>' if system else
            f'<form class="inline-form" action="/admin/categories/{e(cat_id)}/delete" method="post">{v.csrf_hidden(session)}<button class="button button--small button--danger" type="submit" data-confirm="Delete this custom category?">Delete</button></form>'
        )
        table_rows.append(
            f'<tr><td>{e(kind)}<p class="table-note"><code>{e(v.rget(row, "slug"))}</code></p></td>'
            f'<td><form class="inline-form" action="/admin/categories/{e(cat_id)}/update" method="post">{v.csrf_hidden(session)}'
            f'<label class="sr-only" for="{e(prefix)}-label">Label</label><input id="{e(prefix)}-label" name="label" value="{e(label)}">'
            f'<label class="sr-only" for="{e(prefix)}-order">Sort order</label><input id="{e(prefix)}-order" name="sort_order" type="number" min="0" max="9999" value="{e(v.rget(row, "sort_order", 0))}">'
            f'<label class="inline-check"><input type="checkbox" name="active" value="1"{forms.checked(v.rget(row, "active", 1))}> Active</label>'
            f'<button class="button button--small button--dark" type="submit">Save</button></form></td>'
            f'<td>{v.status_badge("approved" if v.rget(row, "active", 1) else "removed")}</td><td>{delete}</td></tr>'
        )
    body = add_form + '<section class="admin-card"><h2>Category options</h2>' + v.simple_table(["Type", "Editable values", "State", "Delete"], table_rows) + '<p class="legal-note">System options can be renamed or deactivated but not deleted. New origin options appear in filters only when an approved listing supports them.</p></section>'
    return v.admin_layout(request, title="Categories", body=body, session=session, active="categories")


def settings(request, session, values, errors) -> str:
    def val(name: str) -> str:
        return str(values.get(name, "") or "")
    body = f"""<section class="admin-card"><span class="eyebrow">Company contact details</span><h2>Public settings</h2>
<p>Values left blank are shown as “Not configured”. These fields and the corresponding environment variables are the only sources of public contact information.</p>
<form class="form" action="/admin/settings" method="post">{v.csrf_hidden(session)}<div class="form-grid">
{v.input_field('public_email', 'Public email', val('public_email'), field_type='email', errors=errors)}
{v.input_field('public_whatsapp', 'Public WhatsApp number', val('public_whatsapp'), errors=errors, placeholder='Include country code')}
{v.input_field('business_email', 'Business inquiry email', val('business_email'), field_type='email', errors=errors)}
</div><button class="button button--primary" type="submit">Save contact settings</button></form>
<p class="legal-note">No address, phone number, email, certification, or partnership is invented by SHIVA. Legal review is required before publishing contact details and terms.</p></section>"""
    return v.admin_layout(request, title="Contact Settings", body=body, session=session, active="settings")
