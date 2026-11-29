# Attendee source dictionary

The field guide in the original workbook supplies the following field names, units and meanings. The importer maps the source filenames to SQLite table names by removing the CSV extension. Source notes and the field guide remain in the unchanged workbook.

## Event

SQLite table `event` uses source key `event_name`.

| Field | Source type | Source meaning |
|---|---|---|
| `event_name` | text | Fictional event display name. |
| `history_start` | date | First covered snapshot date. |
| `history_end` | date | Last covered snapshot date. |
| `event_starts_at` | datetime | Planned event opening timestamp in IST. |
| `event_ends_at` | datetime | Planned event closing timestamp in IST. |
| `timezone` | text | Timezone for selected-day snapshots. |
| `currency` | text | Currency used for marketing spend and reported sponsor values. |
| `fictional` | boolean | All source records are synthetic. |

## Targets

SQLite table `targets` uses source key `effective_at`.

| Field | Source type | Source meaning |
|---|---|---|
| `effective_at` | datetime | This full version of the targets takes effect at this timestamp. |
| `identified_external_people_goal` | number | Target cumulative distinct identified external people. |
| `registration_goal` | number | Target distinct external people with a registration. |
| `unique_external_visitors_goal` | number | Target distinct verified external event visitors. |
| `marketing_budget_inr` | number | Approved marketing spend limit, whole INR. |
| `target_version` | text | Readable label for the dated target plan. |

## Campaigns

SQLite table `campaigns` uses source key `campaign_id`.

| Field | Source type | Source meaning |
|---|---|---|
| `campaign_name` | text | Readable campaign label. campaign_id is the stable campaign key. |
| `channel` | text | Marketing distribution channel label. |
| `target_audience` | text | Intended audience description, not an observed audience count. |
| `objective` | text | Campaign purpose, not proof of an achieved outcome. |
| `owner_name` | text | Readable synthetic owner label. owner_id is the stable owner key. |
| `created_at` | datetime | When this source entity was created, as an ISO8601 IST timestamp. |
| `planned_start_at` | datetime | Planned campaign start known at creation. It is not an actual result. |
| `planned_end_at` | datetime | Planned campaign end known at creation. It is not an actual result. |
| `campaign_id` | text | Stable campaign key. In registrations this is the recorded acquisition source; in interactions it is the action context. Empty on check-ins means unattributed. |
| `owner_id` | text | Stable owner key matching the shared team dictionary. |

## Daily Marketing

SQLite table `campaign_daily` uses source key `activity_id`.

| Field | Source type | Source meaning |
|---|---|---|
| `campaign_name` | text | Readable campaign label. campaign_id is the stable campaign key. |
| `owner_name` | text | Readable synthetic owner label. owner_id is the stable owner key. |
| `activity_date` | date | Daily reporting date in IST, as ISO8601 YYYY-MM-DD. The aggregate is available at end of this day. |
| `impressions` | number | Anonymous daily reported impression events. Not distinct people. |
| `clicks` | number | Anonymous daily reported click events. Not distinct people and not registrations. |
| `reported_reach` | number | Platform-reported reach for this day. Cross-day identity overlap is not supplied, so summing does not give globally unique people. |
| `landing_page_sessions` | number | Anonymous daily landing-page sessions. Includes traffic without an identified person and repeat sessions. |
| `registration_starts` | number | Anonymous daily form-start events. Not unique people or completed registrations. Identified form-start interactions are a subset. |
| `marketing_spend_inr` | number | Net posted marketing ledger amount for this campaign/date in whole INR. Debit minus credit. Draft quotes excluded, import copies deduplicated. Negative values are vendor credits. Tax is not modeled. |
| `platform` | text | Source reporting context for anonymous daily observations. |
| `activity_id` | text | Stable daily reporting record ID. Exact repeated IDs are import copies and count once. |
| `campaign_id` | text | Stable campaign key. In registrations this is the recorded acquisition source; in interactions it is the action context. Empty on check-ins means unattributed. |
| `owner_id` | text | Stable owner key matching the shared team dictionary. |

## People

SQLite table `people` uses source key `person_id`.

| Field | Source type | Source meaning |
|---|---|---|
| `person_name` | text | Synthetic natural full-name display label. Names can repeat; person_id is the identity key. |
| `person_type` | text | external, internal, staff or test. Historical attendee targets apply to distinct external visitors. |
| `first_seen_at` | datetime | When this identity first appears in the supplied acquisition or access records. Earlier than registration where upstream actions exist. |
| `first_touch_source` | text | campaign, internal_registration, walk_in or event_access. An external walk-in can have no campaign or registration. |
| `first_campaign_name` | text | Readable fixed first-source campaign label, if identified. Empty for unattributed walk-ins or event-access identities. |
| `owner_name` | text | Readable synthetic owner label. owner_id is the stable owner key. |
| `person_id` | text | Stable identity key. Preserved from earlier core attendance records or L-prefixed for new unregistered interested people. |
| `first_campaign_id` | text | Stable fixed first-source campaign key. Empty means no campaign assignment, not proof of zero acquisition cost. |
| `owner_id` | text | Stable owner key matching the shared team dictionary. |

## Interest and Engagement

SQLite table `lead_interactions` uses source key `interaction_id`.

| Field | Source type | Source meaning |
|---|---|---|
| `person_name` | text | Synthetic natural full-name display label. Names can repeat; person_id is the identity key. |
| `campaign_name` | text | Readable campaign label. campaign_id is the stable campaign key. |
| `owner_name` | text | Readable synthetic owner label. owner_id is the stable owner key. |
| `occurred_at` | datetime | When this identified engagement action or admission observation occurs, as an ISO8601 IST timestamp. Filter it at or before the selected end of day. |
| `event_type` | text | Dated identified action: page_visit, brochure_download, registration_start, event_question_submitted, nurture_email_sent, nurture_email_opened, nurture_email_clicked or opted_out. |
| `detail` | text | Human-readable description of the identified action. It does not replace the structured event fields. |
| `interaction_id` | text | Unique identified-action record key. |
| `person_id` | text | Stable identity key. Preserved from earlier core attendance records or L-prefixed for new unregistered interested people. |
| `campaign_id` | text | Stable campaign key. In registrations this is the recorded acquisition source; in interactions it is the action context. Empty on check-ins means unattributed. |
| `owner_id` | text | Stable owner key matching the shared team dictionary. |

## Registrations

SQLite table `registrations` uses source key `registration_id`.

| Field | Source type | Source meaning |
|---|---|---|
| `person_name` | text | Synthetic natural full-name display label. Names can repeat; person_id is the identity key. |
| `campaign_name` | text | Readable campaign label. campaign_id is the stable campaign key. |
| `owner_name` | text | Readable synthetic owner label. owner_id is the stable owner key. |
| `registered_at` | datetime | When this registration was created. An earlier lead action is not a completed registration. |
| `registration_id` | text | Stable registration key joining registrations, status history and check-ins. Empty for people without a registration. |
| `person_id` | text | Stable identity key. Preserved from earlier core attendance records or L-prefixed for new unregistered interested people. |
| `campaign_id` | text | Stable campaign key. In registrations this is the recorded acquisition source; in interactions it is the action context. Empty on check-ins means unattributed. |
| `owner_id` | text | Stable owner key matching the shared team dictionary. |

## Registration History

SQLite table `registration_history` uses source key `history_id`.

| Field | Source type | Source meaning |
|---|---|---|
| `person_name` | text | Synthetic natural full-name display label. Names can repeat; person_id is the identity key. |
| `campaign_name` | text | Readable campaign label. campaign_id is the stable campaign key. |
| `owner_name` | text | Readable synthetic owner label. owner_id is the stable owner key. |
| `effective_at` | datetime | When this full registration-state version takes effect. For any date, choose latest eligible version per registration_id. |
| `status` | text | interested, confirmed, cancelled or waitlisted. Reconfirmation updates the same registration/person. |
| `history_id` | text | Stable registration-state version ID. Exact repeated IDs are import copies and count once. |
| `registration_id` | text | Stable registration key joining registrations, status history and check-ins. Empty for people without a registration. |
| `person_id` | text | Stable identity key. Preserved from earlier core attendance records or L-prefixed for new unregistered interested people. |
| `campaign_id` | text | Stable campaign key. In registrations this is the recorded acquisition source; in interactions it is the action context. Empty on check-ins means unattributed. |
| `owner_id` | text | Stable owner key matching the shared team dictionary. |

## Check-ins

SQLite table `checkins` uses source key `event_id`.

| Field | Source type | Source meaning |
|---|---|---|
| `person_name` | text | Synthetic natural full-name display label. Names can repeat; person_id is the identity key. |
| `campaign_name` | text | Readable campaign label. campaign_id is the stable campaign key. |
| `owner_name` | text | Readable synthetic owner label. owner_id is the stable owner key. |
| `occurred_at` | datetime | When this identified engagement action or admission observation occurs, as an ISO8601 IST timestamp. Filter it at or before the selected end of day. |
| `result` | text | admitted, denied or pending. Only admitted+verified records establish a verified admission. |
| `verification` | text | verified or unverified. Pending/unverified observations do not by themselves establish actual attendance. |
| `source` | text | scanner or manual. Manual records can add visitors or overlap scanner records. |
| `event_id` | text | Stable admission-event ID. Exact repeated IDs are import copies and count once. Multiple different admission events can belong to one visitor. |
| `person_id` | text | Stable identity key. Preserved from earlier core attendance records or L-prefixed for new unregistered interested people. |
| `registration_id` | text | Stable registration key joining registrations, status history and check-ins. Empty for people without a registration. |
| `campaign_id` | text | Stable campaign key. In registrations this is the recorded acquisition source; in interactions it is the action context. Empty on check-ins means unattributed. |
| `owner_id` | text | Stable owner key matching the shared team dictionary. |
