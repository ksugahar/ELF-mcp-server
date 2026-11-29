"""Identity checks used by the force-method profile gate."""

from __future__ import annotations

import math
import re
from datetime import datetime


def _document_index_identity_ok(run: dict) -> bool:
    identity = run.get(
        "document_index_release_section_anchor_topic_checksum_generation_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("index_generation", "")).strip()
    release = str(identity.get("document_release", "")).strip()
    sections = identity.get("section_ids")
    anchors = identity.get("section_anchors")
    topics = identity.get("topic_ids")
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "release_index_generation", "section_index_generation", "anchor_index_generation",
            "topic_index_generation", "checksum_index_generation", "result_index_generation"))
        and bool(release) and identity.get("result_document_release") == release
        and isinstance(sections, list) and bool(sections)
        and all(isinstance(item, str) and item.strip() for item in sections)
        and len(set(sections)) == len(sections) and identity.get("result_section_ids") == sections
        and isinstance(anchors, list) and len(anchors) == len(sections)
        and all(isinstance(item, str) and item.strip() for item in anchors)
        and len(set(anchors)) == len(anchors) and identity.get("result_section_anchors") == anchors
        and isinstance(topics, list) and bool(topics)
        and all(isinstance(item, str) and item.strip() for item in topics)
        and len(set(topics)) == len(topics) and identity.get("result_topic_ids") == topics
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("document_sha256", "")).lower()) is not None
        and identity.get("indexed_document_sha256") == identity.get("document_sha256")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("index_sha256", "")).lower()) is not None
        and identity.get("result_index_sha256") == identity.get("index_sha256")
    )


def _public_query_identity_ok(run: dict) -> bool:
    identity = run.get(
        "query_category_schema_doc_version_observable_redaction_generation_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("query_generation", "")).strip()
    category = str(identity.get("category", "")).strip()
    version = str(identity.get("document_version", "")).strip()
    allowlist = identity.get("observable_allowlist")
    returned = identity.get("returned_observable_keys")
    redacted = identity.get("redacted_field_names")
    known_observables = {"force_vector_n", "torque_n_m", "method_name", "demag_margin_ratio"}
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "category_query_generation", "schema_query_generation", "document_query_generation",
            "allowlist_query_generation", "redaction_query_generation", "result_query_generation"))
        and category in {"force_methods", "torque_methods", "demagnetization", "maglev"}
        and identity.get("result_category") == category
        and identity.get("query_schema") == "elf-public-query/v1"
        and identity.get("result_query_schema") == "elf-public-query/v1"
        and bool(version) and identity.get("result_document_version") == version
        and isinstance(allowlist, list) and bool(allowlist)
        and all(isinstance(item, str) and item in known_observables for item in allowlist)
        and len(set(allowlist)) == len(allowlist)
        and isinstance(returned, list) and all(item in allowlist for item in returned)
        and len(set(returned)) == len(returned)
        and isinstance(redacted, list)
        and {"api_token", "license_key", "local_path"}.issubset(set(redacted))
        and identity.get("result_redacted_field_names") == redacted
        and identity.get("redaction_applied") is True
        and identity.get("sensitive_fields_present") == []
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("result_sha256", "")).lower()) is not None
        and identity.get("accepted_result_sha256") == identity.get("result_sha256")
    )


def _document_evidence_identity_ok(run: dict) -> bool:
    identity = run.get(
        "document_edition_language_page_figure_table_anchor_checksum_generation_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("evidence_generation", "")).strip()
    document_id = str(identity.get("document_id", "")).strip()
    edition = str(identity.get("edition", "")).strip()
    language = str(identity.get("language", "")).strip().lower()
    pages = identity.get("page_numbers")
    figures = identity.get("figure_ids")
    tables = identity.get("table_ids")
    anchors = identity.get("anchors")

    def unique_strings(value: object) -> bool:
        return (
            isinstance(value, list)
            and bool(value)
            and all(isinstance(item, str) and item.strip() for item in value)
            and len(set(value)) == len(value)
        )

    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "edition_evidence_generation",
                "language_evidence_generation",
                "page_evidence_generation",
                "figure_evidence_generation",
                "table_evidence_generation",
                "anchor_evidence_generation",
                "checksum_evidence_generation",
                "result_evidence_generation",
            )
        )
        and bool(document_id)
        and identity.get("result_document_id") == document_id
        and bool(edition)
        and identity.get("result_edition") == edition
        and language in {"en", "ja"}
        and str(identity.get("result_language", "")).lower() == language
        and isinstance(pages, list)
        and bool(pages)
        and all(isinstance(item, int) and not isinstance(item, bool) and item > 0 for item in pages)
        and len(set(pages)) == len(pages)
        and identity.get("result_page_numbers") == pages
        and unique_strings(figures)
        and identity.get("result_figure_ids") == figures
        and unique_strings(tables)
        and identity.get("result_table_ids") == tables
        and unique_strings(anchors)
        and identity.get("result_anchors") == anchors
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("document_sha256", "")).lower())
        is not None
        and identity.get("indexed_document_sha256") == identity.get("document_sha256")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("evidence_sha256", "")).lower())
        is not None
        and identity.get("accepted_evidence_sha256") == identity.get("evidence_sha256")
    )


def _public_query_citation_identity_ok(run: dict) -> bool:
    identity = run.get(
        "public_query_synonym_topic_category_version_citation_redaction_generation_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("public_query_generation", "")).strip()
    query_term = str(identity.get("query_term", "")).strip()
    synonyms = identity.get("synonym_terms")
    resolved = str(identity.get("resolved_query_term", "")).strip()
    topic = str(identity.get("canonical_topic", "")).strip()
    category = str(identity.get("category", "")).strip()
    version = str(identity.get("document_version", "")).strip()
    citations = identity.get("citation_allowlist")
    returned = identity.get("returned_citation_ids")
    redacted = identity.get("redacted_field_names")
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "synonym_public_query_generation",
                "topic_public_query_generation",
                "category_public_query_generation",
                "version_public_query_generation",
                "citation_public_query_generation",
                "redaction_public_query_generation",
                "result_public_query_generation",
            )
        )
        and bool(query_term)
        and isinstance(synonyms, list)
        and bool(synonyms)
        and all(isinstance(item, str) and item.strip() for item in synonyms)
        and len(set(synonyms)) == len(synonyms)
        and resolved in {query_term, *synonyms}
        and bool(topic)
        and identity.get("result_canonical_topic") == topic
        and category in {"force_methods", "torque_methods", "demagnetization", "maglev"}
        and identity.get("result_category") == category
        and bool(version)
        and identity.get("result_document_version") == version
        and isinstance(citations, list)
        and bool(citations)
        and all(isinstance(item, str) and item.startswith("doc-") for item in citations)
        and len(set(citations)) == len(citations)
        and isinstance(returned, list)
        and bool(returned)
        and all(item in citations for item in returned)
        and len(set(returned)) == len(returned)
        and isinstance(redacted, list)
        and {"api_token", "license_key", "local_path"}.issubset(set(redacted))
        and identity.get("result_redacted_field_names") == redacted
        and identity.get("redaction_applied") is True
        and identity.get("sensitive_fields_present") == []
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("query_sha256", "")).lower())
        is not None
        and identity.get("result_query_sha256") == identity.get("query_sha256")
    )


def _document_glossary_identity_ok(run: dict) -> bool:
    identity = run.get(
        "document_glossary_alias_command_category_version_anchor_redaction_digest_generation_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("glossary_generation", "")).strip()
    term = str(identity.get("glossary_term", "")).strip()
    aliases = identity.get("alias_terms")
    category = str(identity.get("command_category", "")).strip()
    version = str(identity.get("document_version", "")).strip()
    anchor = str(identity.get("section_anchor", "")).strip()
    redacted = identity.get("redacted_field_names")
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "alias_glossary_generation",
                "category_glossary_generation",
                "version_glossary_generation",
                "anchor_glossary_generation",
                "redaction_glossary_generation",
                "document_glossary_generation",
                "result_glossary_generation",
            )
        )
        and bool(term)
        and identity.get("result_glossary_term") == term
        and isinstance(aliases, list)
        and bool(aliases)
        and all(isinstance(item, str) and item.strip() for item in aliases)
        and len(set(aliases)) == len(aliases)
        and identity.get("resolved_alias_terms") == aliases
        and category in {
            "preprocessing-material",
            "preprocessing-winding",
            "postprocessing-force",
            "postprocessing-torque",
        }
        and identity.get("result_command_category") == category
        and bool(version)
        and identity.get("result_document_version") == version
        and bool(anchor)
        and identity.get("result_section_anchor") == anchor
        and isinstance(redacted, list)
        and {"api_token", "license_key", "local_path"}.issubset(set(redacted))
        and identity.get("result_redacted_field_names") == redacted
        and identity.get("redaction_applied") is True
        and identity.get("sensitive_fields_present") == []
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("document_sha256", "")).lower()
        )
        is not None
        and identity.get("indexed_document_sha256") == identity.get("document_sha256")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower()
        )
        is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _bibliography_evidence_identity_ok(run: dict) -> bool:
    identity = run.get(
        "bibliography_citation_doi_edition_page_figure_allowlist_checksum_generation_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("bibliography_generation", "")).strip()
    bibliography_id = str(identity.get("bibliography_id", "")).strip()
    citation = str(identity.get("citation_text", "")).strip()
    doi = str(identity.get("doi", "")).strip().lower()
    edition = str(identity.get("edition", "")).strip()
    pages = identity.get("page_numbers")
    figures = identity.get("figure_ids")
    allowlist = identity.get("citation_allowlist")
    returned = identity.get("returned_citation_ids")
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "citation_bibliography_generation",
                "doi_bibliography_generation",
                "edition_bibliography_generation",
                "page_bibliography_generation",
                "figure_bibliography_generation",
                "allowlist_bibliography_generation",
                "checksum_bibliography_generation",
                "result_bibliography_generation",
            )
        )
        and bibliography_id.startswith("public-")
        and identity.get("result_bibliography_id") == bibliography_id
        and bool(citation)
        and identity.get("result_citation_text") == citation
        and re.fullmatch(r"10\.\d{4,9}/\S+", doi) is not None
        and str(identity.get("result_doi", "")).lower() == doi
        and bool(edition)
        and identity.get("result_edition") == edition
        and isinstance(pages, list)
        and bool(pages)
        and all(
            isinstance(item, int) and not isinstance(item, bool) and item > 0
            for item in pages
        )
        and len(set(pages)) == len(pages)
        and identity.get("result_page_numbers") == pages
        and isinstance(figures, list)
        and bool(figures)
        and all(isinstance(item, str) and item.strip() for item in figures)
        and len(set(figures)) == len(figures)
        and identity.get("result_figure_ids") == figures
        and isinstance(allowlist, list)
        and bibliography_id in allowlist
        and len(set(allowlist)) == len(allowlist)
        and isinstance(returned, list)
        and bool(returned)
        and all(item in allowlist for item in returned)
        and len(set(returned)) == len(returned)
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("source_sha256", "")).lower()
        )
        is not None
        and identity.get("indexed_source_sha256") == identity.get("source_sha256")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("evidence_sha256", "")).lower()
        )
        is not None
        and identity.get("accepted_evidence_sha256") == identity.get("evidence_sha256")
    )


def _command_option_schema_identity_ok(run: dict) -> bool:
    identity = run.get("command_option_schema_document_generation_identity")
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("command_generation", "")).strip()
    command = str(identity.get("command_name", "")).strip()
    options = identity.get("option_names")
    defaults = identity.get("default_values")
    enum_values = identity.get("enum_values")
    units = identity.get("unit_symbols")
    version = str(identity.get("document_version", "")).strip()
    anchor = str(identity.get("section_anchor", "")).strip()
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "option_command_generation", "default_command_generation",
            "enum_command_generation", "unit_command_generation",
            "document_command_generation", "anchor_command_generation",
            "result_command_generation"))
        and bool(command) and identity.get("result_command_name") == command
        and isinstance(options, list) and bool(options)
        and len(set(options)) == len(options)
        and all(isinstance(item, str) and item.strip() for item in options)
        and identity.get("result_option_names") == options
        and isinstance(defaults, dict) and set(defaults).issubset(set(options))
        and identity.get("result_default_values") == defaults
        and isinstance(enum_values, dict) and set(enum_values).issubset(set(options))
        and all(isinstance(values, list) and values for values in enum_values.values())
        and identity.get("result_enum_values") == enum_values
        and isinstance(units, dict) and set(units).issubset(set(options))
        and all(isinstance(item, str) and item.strip() for item in units.values())
        and identity.get("result_unit_symbols") == units
        and bool(version) and identity.get("result_document_version") == version
        and bool(anchor) and identity.get("result_section_anchor") == anchor
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("document_sha256", "")).lower()) is not None
        and identity.get("indexed_document_sha256") == identity.get("document_sha256")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower()) is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _mao_section_schema_identity_ok(run: dict) -> bool:
    identity = run.get("mao_section_header_column_unit_locale_row_owner_generation_identity")
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("mao_generation", "")).strip()
    header = str(identity.get("section_header", "")).strip()
    columns = identity.get("column_names")
    units = identity.get("unit_symbols")
    owner = str(identity.get("section_owner_id", "")).strip()
    try:
        row_count = int(identity.get("row_count"))
        parsed_row_count = int(identity.get("parsed_row_count"))
        rows = [[float(item) for item in row] for row in identity.get("rows", [])]
        parsed_rows = [[float(item) for item in row] for row in identity.get("parsed_rows", [])]
    except (TypeError, ValueError):
        return False
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "header_mao_generation", "column_mao_generation", "unit_mao_generation",
            "locale_mao_generation", "row_mao_generation", "owner_mao_generation",
            "result_mao_generation"))
        and bool(header) and identity.get("parsed_section_header") == header
        and isinstance(columns, list) and bool(columns)
        and len(set(columns)) == len(columns)
        and all(isinstance(item, str) and item.strip() for item in columns)
        and identity.get("parsed_column_names") == columns
        and isinstance(units, list) and len(units) == len(columns)
        and all(isinstance(item, str) and item.strip() for item in units)
        and identity.get("parsed_unit_symbols") == units
        and identity.get("numeric_locale") == "C-dot"
        and identity.get("parsed_numeric_locale") == "C-dot"
        and row_count >= 1 and parsed_row_count == row_count
        and len(rows) == row_count
        and all(len(row) == len(columns) for row in rows)
        and all(math.isfinite(item) for row in rows for item in row)
        and parsed_rows == rows
        and bool(owner) and identity.get("parsed_section_owner_id") == owner
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("section_sha256", "")).lower()) is not None
        and identity.get("parsed_section_sha256") == identity.get("section_sha256")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("result_sha256", "")).lower()) is not None
        and identity.get("accepted_result_sha256") == identity.get("result_sha256")
    )


def _command_alias_platform_identity_ok(run: dict) -> bool:
    identity = run.get("command_alias_platform_option_version_anchor_document_digest_identity")
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("command_generation", "")).strip()
    command = str(identity.get("canonical_command", "")).strip()
    aliases = identity.get("command_aliases")
    options = identity.get("available_options")
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "alias_command_generation", "platform_command_generation", "option_command_generation",
            "version_command_generation", "anchor_command_generation", "document_command_generation",
            "result_command_generation"))
        and bool(command) and identity.get("resolved_canonical_command") == command
        and isinstance(aliases, list) and bool(aliases) and len(set(aliases)) == len(aliases)
        and all(isinstance(item, str) and item.strip() for item in aliases)
        and identity.get("resolved_command_aliases") == aliases
        and identity.get("platform") == "windows-x64"
        and identity.get("resolved_platform") == "windows-x64"
        and isinstance(options, list) and bool(options) and len(set(options)) == len(options)
        and identity.get("resolved_available_options") == options
        and bool(identity.get("product_version"))
        and identity.get("resolved_product_version") == identity.get("product_version")
        and bool(identity.get("section_anchor"))
        and identity.get("resolved_section_anchor") == identity.get("section_anchor")
        and bool(identity.get("document_owner"))
        and identity.get("resolved_document_owner") == identity.get("document_owner")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("document_sha256", "")).lower()) is not None
        and identity.get("indexed_document_sha256") == identity.get("document_sha256")
    )


def _mao_vector_schema_identity_ok(run: dict) -> bool:
    identity = run.get("mao_vector_component_frame_unit_point_owner_digest_identity")
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("mao_generation", "")).strip()
    components = identity.get("component_order")
    units = identity.get("unit_symbols")
    points = identity.get("point_ids")
    try:
        vectors = [[float(item) for item in row] for row in identity.get("vectors", [])]
        parsed_vectors = [[float(item) for item in row] for row in identity.get("parsed_vectors", [])]
    except (TypeError, ValueError):
        return False
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "component_mao_generation", "frame_mao_generation", "unit_mao_generation",
            "point_mao_generation", "owner_mao_generation", "digest_mao_generation",
            "result_mao_generation"))
        and components == ["x", "y", "z"] and identity.get("parsed_component_order") == components
        and identity.get("coordinate_frame") == "global_cartesian"
        and identity.get("parsed_coordinate_frame") == "global_cartesian"
        and units == ["N", "N", "N"] and identity.get("parsed_unit_symbols") == units
        and isinstance(points, list) and bool(points) and len(set(points)) == len(points)
        and all(isinstance(item, int) and item > 0 for item in points)
        and identity.get("parsed_point_ids") == points
        and len(vectors) == len(points) and all(len(row) == 3 for row in vectors)
        and all(math.isfinite(item) for row in vectors for item in row)
        and parsed_vectors == vectors
        and bool(identity.get("section_owner_id"))
        and identity.get("parsed_section_owner_id") == identity.get("section_owner_id")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("section_sha256", "")).lower()) is not None
        and identity.get("parsed_section_sha256") == identity.get("section_sha256")
    )


def _mao_record_schema_identity_ok(run: dict) -> bool:
    identity = run.get("mao_record_schema_endian_offset_model_observable_unit_file_digest_identity")
    if identity is None: return True
    if not isinstance(identity, dict): return False
    generation = str(identity.get("mao_generation", "")).strip()
    return (
        bool(generation) and all(identity.get(key) == generation for key in ("schema_mao_generation", "endian_mao_generation", "offset_mao_generation", "model_mao_generation", "observable_mao_generation", "unit_mao_generation", "digest_mao_generation", "result_mao_generation"))
        and identity.get("record_schema") == "mao-result-v6" and identity.get("parsed_record_schema") == identity.get("record_schema")
        and identity.get("byte_order") == "little" and identity.get("parsed_byte_order") == "little"
        and isinstance(identity.get("record_offset_bytes"), int) and identity.get("record_offset_bytes") >= 0 and identity.get("parsed_record_offset_bytes") == identity.get("record_offset_bytes")
        and bool(identity.get("model_generation")) and identity.get("parsed_model_generation") == identity.get("model_generation")
        and bool(identity.get("observable_owner")) and identity.get("parsed_observable_owner") == identity.get("observable_owner")
        and isinstance(identity.get("unit_metadata"), dict) and bool(identity.get("unit_metadata")) and identity.get("parsed_unit_metadata") == identity.get("unit_metadata")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("file_sha256", "")).lower()) is not None
        and identity.get("parsed_file_sha256") == identity.get("file_sha256")
    )


def _solver_result_lineage_identity_ok(run: dict) -> bool:
    identity = run.get("solver_entitlement_session_model_run_completion_result_lineage_identity")
    if identity is None: return True
    if not isinstance(identity, dict): return False
    generation = str(identity.get("lineage_generation", "")).strip()
    return (
        bool(generation) and all(identity.get(key) == generation for key in ("session_lineage_generation", "model_lineage_generation", "run_lineage_generation", "completion_lineage_generation", "result_lineage_generation", "digest_lineage_generation"))
        and isinstance(identity.get("entitlement_present"), bool) and isinstance(identity.get("dongle_present"), bool)
        and identity.get("entitlement_is_result_provenance") is False
        and bool(identity.get("solver_session_id")) and identity.get("result_solver_session_id") == identity.get("solver_session_id")
        and bool(identity.get("model_owner")) and identity.get("result_model_owner") == identity.get("model_owner")
        and bool(identity.get("run_owner")) and identity.get("result_run_owner") == identity.get("run_owner")
        and identity.get("completion_marker") == "completed" and identity.get("result_completion_marker") == "completed"
        and bool(identity.get("result_generation")) and identity.get("accepted_result_generation") == identity.get("result_generation")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("artifact_sha256", "")).lower()) is not None
        and identity.get("accepted_artifact_sha256") == identity.get("artifact_sha256")
    )


def _mag_block_record_identity_ok(run: dict) -> bool:
    identity = run.get(
        "mag_block_schema_endian_index_connectivity_material_offset_model_checksum_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("mag_generation", "")).strip()
    connectivity = identity.get("connectivity")
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "schema_mag_generation",
                "endian_mag_generation",
                "index_mag_generation",
                "connectivity_mag_generation",
                "material_mag_generation",
                "offset_mag_generation",
                "model_mag_generation",
                "result_mag_generation",
            )
        )
        and identity.get("record_schema") == "mag-model-block-v6"
        and identity.get("parsed_record_schema") == identity.get("record_schema")
        and identity.get("byte_order") == "little"
        and identity.get("parsed_byte_order") == "little"
        and identity.get("index_base") == 0
        and identity.get("parsed_index_base") == 0
        and isinstance(connectivity, list)
        and len(connectivity) >= 4
        and all(isinstance(item, int) and item >= 0 for item in connectivity)
        and len(set(connectivity)) == len(connectivity)
        and identity.get("parsed_connectivity") == connectivity
        and isinstance(identity.get("material_id"), int)
        and identity.get("material_id") >= 0
        and identity.get("parsed_material_id") == identity.get("material_id")
        and isinstance(identity.get("block_offset_bytes"), int)
        and identity.get("block_offset_bytes") >= 0
        and identity.get("parsed_block_offset_bytes")
        == identity.get("block_offset_bytes")
        and bool(str(identity.get("model_generation", "")).strip())
        and identity.get("parsed_model_generation") == identity.get("model_generation")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("file_sha256", "")).lower()
        )
        is not None
        and identity.get("parsed_file_sha256") == identity.get("file_sha256")
    )


def _mao_stepped_parameter_table_identity_ok(run: dict) -> bool:
    identity = run.get(
        "mao_stepped_parameter_tuple_row_convergence_unit_owner_count_digest_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("step_generation", "")).strip()
    names = identity.get("parameter_names")
    tuples = identity.get("parameter_tuples")
    row_order = identity.get("row_order")
    converged = identity.get("converged")
    if not (
        isinstance(names, list)
        and names
        and all(isinstance(item, str) and item.strip() for item in names)
        and len(set(names)) == len(names)
        and isinstance(tuples, list)
        and tuples
        and all(isinstance(row, list) and len(row) == len(names) for row in tuples)
    ):
        return False
    try:
        numeric_tuples = [[float(item) for item in row] for row in tuples]
    except (TypeError, ValueError):
        return False
    row_count = len(numeric_tuples)
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "tuple_step_generation",
                "row_step_generation",
                "convergence_step_generation",
                "unit_step_generation",
                "owner_step_generation",
                "count_step_generation",
                "digest_step_generation",
                "result_step_generation",
            )
        )
        and identity.get("parsed_parameter_names") == names
        and all(math.isfinite(item) for row in numeric_tuples for item in row)
        and identity.get("parsed_parameter_tuples") == numeric_tuples
        and row_order == list(range(row_count))
        and identity.get("parsed_row_order") == row_order
        and isinstance(converged, list)
        and len(converged) == row_count
        and all(item is True for item in converged)
        and identity.get("parsed_converged") == converged
        and bool(str(identity.get("observable_unit", "")).strip())
        and identity.get("parsed_observable_unit") == identity.get("observable_unit")
        and bool(str(identity.get("model_owner", "")).strip())
        and identity.get("parsed_model_owner") == identity.get("model_owner")
        and bool(str(identity.get("run_owner", "")).strip())
        and identity.get("parsed_run_owner") == identity.get("run_owner")
        and identity.get("row_count") == row_count
        and identity.get("parsed_row_count") == row_count
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("artifact_sha256", "")).lower()
        )
        is not None
        and identity.get("parsed_artifact_sha256")
        == identity.get("artifact_sha256")
    )


def _mag_material_variable_record_identity_ok(run: dict) -> bool:
    identity = run.get(
        "mag_material_variable_record_offset_count_unit_bh_order_material_crc_model_file_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("material_generation", "")).strip()
    try:
        offsets = [int(item) for item in identity.get("record_offsets_bytes", [])]
        parsed_offsets = [
            int(item) for item in identity.get("parsed_record_offsets_bytes", [])
        ]
        point_count = int(identity.get("point_count"))
        parsed_point_count = int(identity.get("parsed_point_count"))
        points = [
            [float(item) for item in row] for row in identity.get("bh_points", [])
        ]
        parsed_points = [
            [float(item) for item in row]
            for row in identity.get("parsed_bh_points", [])
        ]
        material_id = int(identity.get("material_id"))
        parsed_material_id = int(identity.get("parsed_material_id"))
    except (TypeError, ValueError):
        return False
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "offset_generation",
                "count_generation",
                "unit_generation",
                "bh_generation",
                "order_generation",
                "index_generation",
                "crc_generation",
                "model_generation",
                "file_generation",
                "result_generation",
            )
        )
        and len(offsets) == point_count
        and point_count >= 2
        and offsets[0] >= 0
        and all(left < right for left, right in zip(offsets, offsets[1:]))
        and parsed_offsets == offsets
        and parsed_point_count == point_count
        and identity.get("field_unit") == "A/m"
        and identity.get("parsed_field_unit") == identity.get("field_unit")
        and identity.get("flux_density_unit") == "T"
        and identity.get("parsed_flux_density_unit")
        == identity.get("flux_density_unit")
        and len(points) == point_count
        and all(len(row) == 2 for row in points)
        and all(math.isfinite(item) for row in points for item in row)
        and all(left[0] < right[0] for left, right in zip(points, points[1:]))
        and all(left[1] <= right[1] for left, right in zip(points, points[1:]))
        and parsed_points == points
        and material_id >= 0
        and parsed_material_id == material_id
        and re.fullmatch(
            r"[0-9a-f]{8}", str(identity.get("record_crc32", "")).lower()
        )
        is not None
        and identity.get("parsed_record_crc32") == identity.get("record_crc32")
        and bool(str(identity.get("model_generation_id", "")).strip())
        and identity.get("parsed_model_generation_id")
        == identity.get("model_generation_id")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("file_sha256", "")).lower()
        )
        is not None
        and identity.get("parsed_file_sha256") == identity.get("file_sha256")
    )


def _mao_transient_table_identity_ok(run: dict) -> bool:
    identity = run.get(
        "mao_transient_channel_header_sample_time_unit_event_completion_owner_count_digest_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("transient_generation", "")).strip()
    headers = [str(item).strip() for item in identity.get("channel_headers", [])]
    parsed_headers = [
        str(item).strip() for item in identity.get("parsed_channel_headers", [])
    ]
    units = [str(item).strip() for item in identity.get("channel_units", [])]
    parsed_units = [
        str(item).strip() for item in identity.get("parsed_channel_units", [])
    ]
    try:
        sample_times = [
            float(item) for item in identity.get("sample_times_s", [])
        ]
        parsed_sample_times = [
            float(item) for item in identity.get("parsed_sample_times_s", [])
        ]
        rows = [[float(item) for item in row] for row in identity.get("rows", [])]
        parsed_rows = [
            [float(item) for item in row] for row in identity.get("parsed_rows", [])
        ]
        event_row = int(identity.get("event_row_index"))
        parsed_event_row = int(identity.get("parsed_event_row_index"))
        row_count = int(identity.get("row_count"))
        parsed_row_count = int(identity.get("parsed_row_count"))
    except (TypeError, ValueError):
        return False
    expected_event_row = (
        max(range(len(rows)), key=lambda index: abs(rows[index][1]))
        if rows and all(len(row) >= 2 for row in rows)
        else -1
    )
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "channel_generation",
                "sample_generation",
                "unit_generation",
                "event_generation",
                "completion_generation",
                "owner_generation",
                "count_generation",
                "digest_generation",
                "result_generation",
            )
        )
        and headers == ["time", "current", "force"]
        and len(set(headers)) == len(headers)
        and parsed_headers == headers
        and units == ["s", "A", "N"]
        and parsed_units == units
        and len(sample_times) >= 3
        and all(math.isfinite(item) for item in sample_times)
        and all(
            left < right for left, right in zip(sample_times, sample_times[1:])
        )
        and parsed_sample_times == sample_times
        and len(rows) == row_count == len(sample_times)
        and all(len(row) == len(headers) for row in rows)
        and all(math.isfinite(item) for row in rows for item in row)
        and all(
            math.isclose(row[0], time, rel_tol=0.0, abs_tol=1.0e-15)
            for row, time in zip(rows, sample_times)
        )
        and parsed_rows == rows
        and event_row == expected_event_row
        and parsed_event_row == event_row
        and identity.get("solver_completed") is True
        and identity.get("parsed_solver_completed") is True
        and bool(str(identity.get("model_owner", "")).strip())
        and identity.get("parsed_model_owner") == identity.get("model_owner")
        and bool(str(identity.get("run_owner", "")).strip())
        and identity.get("parsed_run_owner") == identity.get("run_owner")
        and parsed_row_count == row_count
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("artifact_sha256", "")).lower()
        )
        is not None
        and identity.get("parsed_artifact_sha256")
        == identity.get("artifact_sha256")
    )


def _mao_table_graph_identity_ok(run: dict) -> bool:
    identity = run.get(
        "mao_table_graph_axis_unit_case_solver_version_timestamp_export_owner_digest_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("mao_view_generation", "")).strip()
    try:
        case_row = identity.get("case_row", [])
        parsed_case_row = identity.get("parsed_case_row", [])
        if len(case_row) != 3 or len(parsed_case_row) != 3:
            return False
        normalized_case_row = [
            str(case_row[0]).strip(),
            float(case_row[1]),
            float(case_row[2]),
        ]
        normalized_parsed_case_row = [
            str(parsed_case_row[0]).strip(),
            float(parsed_case_row[1]),
            float(parsed_case_row[2]),
        ]
        exported_at = datetime.fromisoformat(
            str(identity.get("exported_at_utc", "")).replace("Z", "+00:00")
        )
        parsed_exported_at = datetime.fromisoformat(
            str(identity.get("parsed_exported_at_utc", "")).replace("Z", "+00:00")
        )
    except (TypeError, ValueError):
        return False
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "table_generation",
                "graph_generation",
                "x_axis_generation",
                "y_axis_generation",
                "case_generation",
                "solver_generation",
                "timestamp_generation",
                "export_generation",
                "owner_generation",
                "digest_generation",
                "result_generation",
            )
        )
        and bool(str(identity.get("table_id", "")).strip())
        and identity.get("parsed_table_id") == identity.get("table_id")
        and bool(str(identity.get("graph_id", "")).strip())
        and identity.get("parsed_graph_id") == identity.get("graph_id")
        and identity.get("x_axis_name") == "position"
        and identity.get("parsed_x_axis_name") == identity.get("x_axis_name")
        and identity.get("x_axis_unit") == "mm"
        and identity.get("parsed_x_axis_unit") == identity.get("x_axis_unit")
        and identity.get("y_axis_name") == "force"
        and identity.get("parsed_y_axis_name") == identity.get("y_axis_name")
        and identity.get("y_axis_unit") == "N"
        and identity.get("parsed_y_axis_unit") == identity.get("y_axis_unit")
        and bool(normalized_case_row[0])
        and all(math.isfinite(item) for item in normalized_case_row[1:])
        and normalized_parsed_case_row == normalized_case_row
        and re.fullmatch(r"\d+\.\d+(?:\.\d+)?", str(identity.get("solver_version", "")))
        is not None
        and identity.get("parsed_solver_version") == identity.get("solver_version")
        and exported_at.tzinfo is not None
        and parsed_exported_at == exported_at
        and bool(str(identity.get("export_generation_id", "")).strip())
        and identity.get("parsed_export_generation_id")
        == identity.get("export_generation_id")
        and bool(str(identity.get("source_owner", "")).strip())
        and identity.get("parsed_source_owner") == identity.get("source_owner")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("artifact_sha256", "")).lower()
        )
        is not None
        and identity.get("parsed_artifact_sha256") == identity.get("artifact_sha256")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower()
        )
        is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _document_option_identity_ok(run: dict) -> bool:
    identity = run.get(
        "document_option_enum_default_version_scope_example_revision_boundary_response_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("document_option_generation", "")).strip()
    enum_members = [str(item).strip() for item in identity.get("enum_members", [])]
    resolved_enum_members = [
        str(item).strip() for item in identity.get("resolved_enum_members", [])
    ]
    default_value = str(identity.get("default_value", "")).strip()
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "option_generation",
                "enum_generation",
                "default_generation",
                "version_generation",
                "scope_generation",
                "example_generation",
                "revision_generation",
                "boundary_generation",
                "response_generation",
            )
        )
        and bool(str(identity.get("option_name", "")).strip())
        and identity.get("resolved_option_name") == identity.get("option_name")
        and len(enum_members) >= 2
        and all(enum_members)
        and len(set(enum_members)) == len(enum_members)
        and resolved_enum_members == enum_members
        and default_value in enum_members
        and identity.get("resolved_default_value") == default_value
        and re.fullmatch(
            r"\d+\.\d+(?:\.\d+)?",
            str(identity.get("available_since_version", "")),
        )
        is not None
        and identity.get("resolved_available_since_version")
        == identity.get("available_since_version")
        and bool(str(identity.get("argument_scope", "")).strip())
        and identity.get("resolved_argument_scope") == identity.get("argument_scope")
        and re.fullmatch(
            r"[0-9a-f]{64}",
            str(identity.get("documented_example_sha256", "")).lower(),
        )
        is not None
        and identity.get("resolved_documented_example_sha256")
        == identity.get("documented_example_sha256")
        and bool(str(identity.get("documentation_revision", "")).strip())
        and identity.get("resolved_documentation_revision")
        == identity.get("documentation_revision")
        and identity.get("public_boundary") == "documentation_only"
        and identity.get("resolved_public_boundary")
        == identity.get("public_boundary")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower()
        )
        is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _input_schema_identity_ok(run: dict) -> bool:
    identity = run.get(
        "input_section_continuation_encoding_unit_dependency_enum_release_owner_schema_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("input_schema_generation", "")).strip()
    sections = identity.get("section_order")
    continuations = identity.get("continuation_markers")
    release = str(identity.get("available_since_release", "")).strip()
    owner = str(identity.get("document_owner", "")).strip()
    scope = str(identity.get("enum_scope", "")).strip()
    dependency = str(identity.get("dependency_expression", "")).strip()
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "section_generation",
                "continuation_generation",
                "encoding_generation",
                "unit_generation",
                "dependency_generation",
                "enum_generation",
                "release_generation",
                "owner_generation",
                "schema_generation",
                "response_generation",
            )
        )
        and isinstance(sections, list)
        and len(sections) >= 2
        and all(isinstance(item, str) and item.strip() for item in sections)
        and len(set(sections)) == len(sections)
        and identity.get("parsed_section_order") == sections
        and isinstance(continuations, list)
        and bool(continuations)
        and len(continuations) <= 4
        and all(isinstance(item, str) and item for item in continuations)
        and len(set(continuations)) == len(continuations)
        and identity.get("parsed_continuation_markers") == continuations
        and identity.get("text_encoding") in {"utf-8", "shift_jis"}
        and identity.get("parsed_text_encoding") == identity.get("text_encoding")
        and identity.get("length_unit") in {"m", "cm", "mm"}
        and identity.get("parsed_length_unit") == identity.get("length_unit")
        and bool(str(identity.get("dependent_option", "")).strip())
        and identity.get("parsed_dependent_option") == identity.get("dependent_option")
        and bool(dependency)
        and identity.get("parsed_dependency_expression") == dependency
        and bool(scope)
        and not scope.startswith("private.")
        and identity.get("parsed_enum_scope") == scope
        and re.fullmatch(r"\d+\.\d+", release) is not None
        and identity.get("parsed_available_since_release") == release
        and bool(owner)
        and not owner.startswith("private/")
        and identity.get("parsed_document_owner") == owner
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("schema_sha256", "")).lower()
        )
        is not None
        and identity.get("parsed_schema_sha256") == identity.get("schema_sha256")
        and identity.get("public_boundary") == "documentation_only"
        and identity.get("resolved_public_boundary") == identity.get("public_boundary")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower()
        )
        is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _bilingual_citation_identity_ok(run: dict) -> bool:
    identity = run.get(
        "bilingual_keyword_alias_section_page_release_scope_citation_boundary_owner_response_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("bilingual_index_generation", "")).strip()
    japanese_alias = str(identity.get("japanese_keyword_alias", "")).strip()
    english_alias = str(identity.get("english_keyword_alias", "")).strip()
    section = str(identity.get("document_section", "")).strip()
    release = str(identity.get("document_release", "")).strip()
    scope = str(identity.get("option_scope", "")).strip()
    owner = str(identity.get("source_owner", "")).strip()
    page = identity.get("document_page")
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "alias_generation",
                "section_generation",
                "page_generation",
                "release_generation",
                "scope_generation",
                "citation_generation",
                "boundary_generation",
                "owner_generation",
                "response_generation",
            )
        )
        and bool(japanese_alias)
        and bool(english_alias)
        and japanese_alias != english_alias
        and identity.get("resolved_japanese_keyword_alias") == japanese_alias
        and identity.get("resolved_english_keyword_alias") == english_alias
        and bool(section)
        and not section.startswith("private/")
        and identity.get("resolved_document_section") == section
        and isinstance(page, int)
        and not isinstance(page, bool)
        and page > 0
        and identity.get("resolved_document_page") == page
        and re.fullmatch(r"\d+\.\d+", release) is not None
        and identity.get("resolved_document_release") == release
        and bool(scope)
        and not scope.startswith("private.")
        and identity.get("resolved_option_scope") == scope
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("cited_excerpt_sha256", "")).lower()
        )
        is not None
        and identity.get("resolved_cited_excerpt_sha256")
        == identity.get("cited_excerpt_sha256")
        and identity.get("public_boundary") == "documentation_only"
        and identity.get("resolved_public_boundary") == identity.get("public_boundary")
        and bool(owner)
        and not owner.startswith("private/")
        and identity.get("resolved_source_owner") == owner
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower()
        )
        is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _document_equation_identity_ok(run: dict) -> bool:
    identity = run.get(
        "document_equation_symbol_unit_sign_section_release_citation_owner_response_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("equation_generation", "")).strip()
    symbols = identity.get("symbols")
    units = identity.get("symbol_units")
    page = identity.get("document_page")
    section = str(identity.get("document_section", "")).strip()
    owner = str(identity.get("document_owner", "")).strip()
    if not isinstance(symbols, list) or not isinstance(units, list):
        return False
    unit_rows_ok = all(
        isinstance(row, list)
        and len(row) == 2
        and isinstance(row[0], str)
        and row[0].strip()
        and isinstance(row[1], str)
        and row[1].strip()
        for row in units
    )
    unit_symbols = [row[0] for row in units] if unit_rows_ok else []
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "symbol_generation",
                "unit_generation",
                "sign_generation",
                "section_generation",
                "release_generation",
                "citation_generation",
                "owner_generation",
                "response_generation",
            )
        )
        and bool(str(identity.get("equation_id", "")).strip())
        and identity.get("resolved_equation_id") == identity.get("equation_id")
        and len(symbols) >= 2
        and all(isinstance(item, str) and item.strip() for item in symbols)
        and len(set(symbols)) == len(symbols)
        and identity.get("resolved_symbols") == symbols
        and unit_rows_ok
        and len(unit_symbols) == len(symbols)
        and set(unit_symbols) == set(symbols)
        and len(set(unit_symbols)) == len(unit_symbols)
        and identity.get("resolved_symbol_units") == units
        and bool(str(identity.get("sign_convention", "")).strip())
        and identity.get("resolved_sign_convention") == identity.get("sign_convention")
        and bool(section)
        and not section.startswith("private/")
        and identity.get("resolved_document_section") == section
        and isinstance(page, int)
        and not isinstance(page, bool)
        and page > 0
        and identity.get("resolved_document_page") == page
        and re.fullmatch(r"\d+\.\d+", str(identity.get("document_release", "")))
        is not None
        and identity.get("resolved_document_release") == identity.get("document_release")
        and identity.get("release_scope") == "documentation_only"
        and identity.get("resolved_release_scope") == identity.get("release_scope")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("citation_sha256", "")).lower()
        )
        is not None
        and identity.get("resolved_citation_sha256") == identity.get("citation_sha256")
        and bool(owner)
        and not owner.startswith("private/")
        and identity.get("resolved_document_owner") == owner
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower()
        )
        is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _input_region_reference_identity_ok(run: dict) -> bool:
    identity = run.get(
        "input_region_material_source_boundary_numbering_continuation_unit_release_owner_response_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("input_generation", "")).strip()
    regions = identity.get("region_numbers")
    materials = identity.get("material_references")
    sources = identity.get("source_references")
    boundaries = identity.get("boundary_references")
    continuations = identity.get("continuation_markers")
    owner = str(identity.get("document_owner", "")).strip()
    if not isinstance(regions, list):
        return False

    def reference_rows(value: object, prefix: str) -> bool:
        return (
            isinstance(value, list)
            and bool(value)
            and all(
                isinstance(row, list)
                and len(row) == 2
                and isinstance(row[0], int)
                and not isinstance(row[0], bool)
                and row[0] in regions
                and isinstance(row[1], str)
                and row[1].startswith(prefix)
                and len(row[1]) > len(prefix)
                for row in value
            )
        )

    material_ok = reference_rows(materials, "material:")
    source_ok = reference_rows(sources, "source:")
    boundary_ok = reference_rows(boundaries, "boundary:")
    material_regions = {row[0] for row in materials} if material_ok else set()
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "region_generation",
                "material_generation",
                "source_generation",
                "boundary_generation",
                "continuation_generation",
                "unit_generation",
                "release_generation",
                "owner_generation",
                "response_generation",
            )
        )
        and len(regions) >= 2
        and all(
            isinstance(item, int) and not isinstance(item, bool) and item > 0
            for item in regions
        )
        and len(set(regions)) == len(regions)
        and regions == sorted(regions)
        and identity.get("parsed_region_numbers") == regions
        and material_ok
        and material_regions == set(regions)
        and identity.get("parsed_material_references") == materials
        and source_ok
        and identity.get("parsed_source_references") == sources
        and boundary_ok
        and identity.get("parsed_boundary_references") == boundaries
        and isinstance(continuations, list)
        and bool(continuations)
        and len(continuations) <= 4
        and all(item in {"\\", "&"} for item in continuations)
        and len(set(continuations)) == len(continuations)
        and identity.get("parsed_continuation_markers") == continuations
        and identity.get("length_unit") in {"m", "cm", "mm"}
        and identity.get("parsed_length_unit") == identity.get("length_unit")
        and re.fullmatch(r"\d+\.\d+", str(identity.get("schema_release", "")))
        is not None
        and identity.get("parsed_schema_release") == identity.get("schema_release")
        and bool(owner)
        and not owner.startswith("private/")
        and identity.get("parsed_document_owner") == owner
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower()
        )
        is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _mao_output_identity_ok(run: dict) -> bool:
    identity = run.get(
        "mao_output_section_record_unit_case_iteration_owner_input_output_digest_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("mao_generation", "")).strip()
    section = str(identity.get("section_name", "")).strip()
    units = identity.get("unit_convention")
    owner = str(identity.get("run_owner", "")).strip()
    try:
        record_count = int(identity.get("record_count"))
        iteration = int(identity.get("nonlinear_iteration"))
    except (TypeError, ValueError):
        return False
    mirrored = (
        "output_extension", "section_name", "record_count", "unit_convention",
        "analysis_case", "nonlinear_iteration", "run_owner", "input_sha256",
        "output_sha256",
    )
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "section_generation", "record_generation", "unit_generation",
            "case_generation", "iteration_generation", "owner_generation",
            "input_generation", "output_generation", "response_generation"))
        and identity.get("output_extension") == ".mao"
        and bool(section)
        and record_count > 0
        and isinstance(units, list)
        and len(units) >= 2
        and all(isinstance(item, str) and item.strip() for item in units)
        and bool(str(identity.get("analysis_case", "")).strip())
        and iteration >= 0
        and bool(owner)
        and not owner.startswith("private/")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("input_sha256", "")).lower())
        is not None
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("output_sha256", "")).lower())
        is not None
        and all(identity.get(f"parsed_{field}") == identity.get(field) for field in mirrored)
    )


def _document_table_identity_ok(run: dict) -> bool:
    identity = run.get(
        "document_table_interpolation_axis_order_row_column_unit_release_selected_row_owner_citation_response_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("table_generation", "")).strip()
    axis = str(identity.get("interpolation_axis", "")).strip()
    order = str(identity.get("interpolation_order", "")).strip()
    owner = str(identity.get("document_owner", "")).strip()
    rows = identity.get("selected_row")
    row_ok = (
        isinstance(rows, list)
        and len(rows) >= 2
        and all(
            isinstance(row, list)
            and len(row) == 2
            and isinstance(row[0], str)
            and row[0].strip()
            and isinstance(row[1], (int, float))
            and not isinstance(row[1], bool)
            and math.isfinite(float(row[1]))
            for row in rows
        )
    )
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "axis_generation", "order_generation", "unit_generation",
            "release_generation", "row_generation", "owner_generation",
            "citation_generation", "response_generation"))
        and axis.endswith("_hz")
        and identity.get("resolved_interpolation_axis") == axis
        and order in {"linear", "nearest"}
        and identity.get("resolved_interpolation_order") == order
        and identity.get("row_unit") == "Hz"
        and identity.get("resolved_row_unit") == identity.get("row_unit")
        and bool(str(identity.get("column_unit", "")).strip())
        and identity.get("resolved_column_unit") == identity.get("column_unit")
        and re.fullmatch(r"\d+\.\d+", str(identity.get("document_release", "")))
        is not None
        and identity.get("resolved_document_release") == identity.get("document_release")
        and identity.get("release_applicability") == "6.x"
        and identity.get("resolved_release_applicability")
        == identity.get("release_applicability")
        and row_ok
        and identity.get("resolved_selected_row") == rows
        and bool(owner)
        and not owner.startswith("private/")
        and identity.get("resolved_document_owner") == owner
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("citation_sha256", "")).lower())
        is not None
        and identity.get("resolved_citation_sha256") == identity.get("citation_sha256")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower())
        is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _command_grammar_identity_ok(run: dict) -> bool:
    identity = run.get(
        "command_grammar_required_mutex_dependency_default_unit_release_citation_owner_response_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("grammar_generation", "")).strip()
    command = str(identity.get("command_name", "")).strip()
    options = identity.get("option_names")
    required = identity.get("required_options")
    mutex_groups = identity.get("mutually_exclusive_groups")
    dependencies = identity.get("dependency_rules")
    defaults = identity.get("default_values")
    units = identity.get("option_units")
    owner = str(identity.get("document_owner", "")).strip()
    options_ok = (
        isinstance(options, list)
        and bool(options)
        and all(isinstance(item, str) and item.strip() for item in options)
        and len(set(options)) == len(options)
    )
    option_set = set(options) if options_ok else set()
    required_ok = (
        isinstance(required, list)
        and bool(required)
        and all(isinstance(item, str) and item in option_set for item in required)
        and len(set(required)) == len(required)
    )
    mutex_ok = (
        isinstance(mutex_groups, list)
        and bool(mutex_groups)
        and all(
            isinstance(group, list)
            and len(group) >= 2
            and len(set(group)) == len(group)
            and all(isinstance(item, str) and item in option_set for item in group)
            for group in mutex_groups
        )
    )
    dependency_ok = (
        isinstance(dependencies, list)
        and bool(dependencies)
        and all(
            isinstance(rule, list)
            and len(rule) == 2
            and rule[0] != rule[1]
            and all(isinstance(item, str) and item in option_set for item in rule)
            for rule in dependencies
        )
    )
    defaults_ok = (
        isinstance(defaults, dict)
        and bool(defaults)
        and set(defaults).issubset(option_set)
    )
    units_ok = (
        isinstance(units, dict)
        and bool(units)
        and set(units).issubset(option_set)
        and all(isinstance(unit, str) and unit.strip() for unit in units.values())
    )
    if defaults_ok and mutex_ok:
        active_defaults = {key for key, item in defaults.items() if bool(item)}
        defaults_ok = all(
            len(active_defaults.intersection(group)) <= 1 for group in mutex_groups
        )
    mirrored = (
        "command_name", "option_names", "required_options",
        "mutually_exclusive_groups", "dependency_rules", "default_values",
        "option_units", "release_scope", "section_citation", "document_owner",
    )
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "option_generation", "required_generation", "mutex_generation",
            "dependency_generation", "default_generation", "unit_generation",
            "release_generation", "citation_generation", "owner_generation",
            "response_generation"))
        and bool(command)
        and options_ok and required_ok and mutex_ok and dependency_ok
        and defaults_ok and units_ok
        and identity.get("release_scope") == "6.x"
        and command in str(identity.get("section_citation", ""))
        and bool(owner) and not owner.startswith("private")
        and all(identity.get(f"resolved_{field}") == identity.get(field) for field in mirrored)
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("citation_sha256", "")).lower())
        is not None
        and identity.get("resolved_citation_sha256") == identity.get("citation_sha256")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower())
        is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _vector_output_identity_ok(run: dict) -> bool:
    identity = run.get(
        "vector_output_basis_component_order_handedness_unit_transform_record_release_citation_response_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("vector_generation", "")).strip()
    transform = identity.get("local_to_global_transform")
    source = identity.get("source_vector")
    observed = identity.get("global_vector")
    owner = str(identity.get("record_owner", "")).strip()
    matrix_ok = (
        isinstance(transform, list)
        and len(transform) == 3
        and all(isinstance(row, list) and len(row) == 3 for row in transform)
        and all(
            isinstance(item, (int, float))
            and not isinstance(item, bool)
            and math.isfinite(float(item))
            for row in transform
            for item in row
        )
    )
    vectors_ok = (
        isinstance(source, list)
        and isinstance(observed, list)
        and len(source) == len(observed) == 3
        and all(
            isinstance(item, (int, float))
            and not isinstance(item, bool)
            and math.isfinite(float(item))
            for item in source + observed
        )
    )
    orthonormal = False
    expected: list[float] = []
    if matrix_ok and vectors_ok:
        matrix = [[float(item) for item in row] for row in transform]
        rows_orthonormal = all(
            math.isclose(
                sum(matrix[i][k] * matrix[j][k] for k in range(3)),
                1.0 if i == j else 0.0,
                rel_tol=0.0,
                abs_tol=1.0e-12,
            )
            for i in range(3)
            for j in range(3)
        )
        determinant = (
            matrix[0][0] * (matrix[1][1] * matrix[2][2] - matrix[1][2] * matrix[2][1])
            - matrix[0][1] * (matrix[1][0] * matrix[2][2] - matrix[1][2] * matrix[2][0])
            + matrix[0][2] * (matrix[1][0] * matrix[2][1] - matrix[1][1] * matrix[2][0])
        )
        orthonormal = rows_orthonormal and math.isclose(
            determinant, 1.0, rel_tol=0.0, abs_tol=1.0e-12
        )
        try:
            scale = float(identity.get("unit_scale"))
        except (TypeError, ValueError):
            scale = math.nan
        expected = [
            sum(matrix[i][j] * float(source[j]) * scale for j in range(3))
            for i in range(3)
        ]
    else:
        scale = math.nan
    mirrored = (
        "coordinate_basis", "component_order", "handedness", "source_unit",
        "output_unit", "unit_scale", "local_to_global_transform",
        "source_vector", "global_vector", "record_owner", "schema_release",
    )
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "basis_generation", "component_generation", "handedness_generation",
            "unit_generation", "transform_generation", "record_generation",
            "release_generation", "citation_generation", "response_generation"))
        and identity.get("coordinate_basis") == "global_cartesian"
        and identity.get("component_order") == ["x", "y", "z"]
        and identity.get("handedness") == "right_handed"
        and identity.get("source_unit") == "mT"
        and identity.get("output_unit") == "T"
        and math.isclose(scale, 1.0e-3, rel_tol=0.0, abs_tol=1.0e-15)
        and matrix_ok and vectors_ok and orthonormal
        and all(
            math.isclose(float(item), reference, rel_tol=1.0e-12, abs_tol=1.0e-12)
            for item, reference in zip(observed, expected)
        )
        and bool(owner) and not owner.startswith("private")
        and re.fullmatch(r"6\.\d+", str(identity.get("schema_release", ""))) is not None
        and all(identity.get(f"resolved_{field}") == identity.get(field) for field in mirrored)
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("citation_sha256", "")).lower())
        is not None
        and identity.get("resolved_citation_sha256") == identity.get("citation_sha256")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("response_sha256", "")).lower())
        is not None
        and identity.get("accepted_response_sha256") == identity.get("response_sha256")
    )


def _result_table_identity_ok(run: dict) -> bool:
    identity = run.get(
        "result_table_variable_unit_step_sort_complex_owner_file_response_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("table_generation", "")).strip()
    steps = identity.get("step_keys")
    order = identity.get("row_order")
    mirrored = (
        "variable_name", "value_unit", "step_keys", "row_order",
        "complex_value_convention", "analysis_owner",
        "result_file_generation",
    )
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "variable_generation", "unit_generation", "step_generation",
            "sort_generation", "complex_generation", "owner_generation",
            "file_generation", "response_generation"))
        and all(identity.get(f"resolved_{field}") == identity.get(field) for field in mirrored)
        and bool(str(identity.get("variable_name", "")).strip())
        and bool(str(identity.get("value_unit", "")).strip())
        and isinstance(steps, list) and len(steps) >= 2
        and all(isinstance(item, str) and item.strip() for item in steps)
        and len(set(steps)) == len(steps)
        and isinstance(order, list) and order == list(range(len(steps)))
        and identity.get("complex_value_convention") == "real_imag_columns"
        and str(identity.get("analysis_owner", "")).startswith("analysis:")
        and str(identity.get("result_file_generation", "")).startswith("result-file-")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("table_response_sha256", "")).lower()) is not None
        and identity.get("accepted_table_response_sha256") == identity.get("table_response_sha256")
    )


def _import_remap_identity_ok(run: dict) -> bool:
    identity = run.get(
        "import_region_material_boundary_element_mesh_model_source_result_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("import_generation", "")).strip()
    regions = identity.get("region_ids")
    materials = identity.get("material_assignments")
    boundaries = identity.get("boundary_remap")
    try:
        order = int(identity.get("element_order"))
    except (TypeError, ValueError):
        return False
    mirrored = (
        "region_ids", "material_assignments", "boundary_remap", "element_order",
        "mesh_generation", "model_owner", "source_sha256",
    )
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "region_generation", "material_generation", "boundary_generation",
            "element_generation", "mesh_lineage_generation", "owner_generation",
            "source_generation", "result_generation"))
        and all(identity.get(f"resolved_{field}") == identity.get(field) for field in mirrored)
        and isinstance(regions, list) and len(regions) >= 2
        and all(isinstance(item, int) and not isinstance(item, bool) and item > 0 for item in regions)
        and regions == sorted(regions) and len(set(regions)) == len(regions)
        and isinstance(materials, dict) and set(materials) == {str(item) for item in regions}
        and all(isinstance(item, str) and item.strip() for item in materials.values())
        and isinstance(boundaries, dict) and bool(boundaries)
        and all(str(key).isdigit() and str(value).strip() for key, value in boundaries.items())
        and order in {1, 2}
        and str(identity.get("mesh_generation", "")).startswith("mesh-")
        and str(identity.get("model_owner", "")).startswith("model:")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("source_sha256", "")).lower()) is not None
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("result_sha256", "")).lower()) is not None
        and identity.get("accepted_result_sha256") == identity.get("result_sha256")
    )


def _solver_matrix_replay_identity_ok(run: dict) -> bool:
    identity = run.get(
        "solver_matrix_reorder_preconditioner_iteration_residual_convergence_analysis_resultfile_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("solver_generation", "")).strip()
    try:
        shape = [int(item) for item in identity.get("matrix_shape", [])]
        nnz = int(identity.get("matrix_nnz"))
        iterations = int(identity.get("iteration_count"))
        residuals = [float(item) for item in identity.get("residual_history", [])]
        tolerance = float(identity.get("relative_tolerance"))
    except (TypeError, ValueError):
        return False
    mirrored = (
        "matrix_shape", "matrix_nnz", "reordering", "preconditioner",
        "iteration_count", "residual_history", "relative_tolerance", "converged",
        "analysis_owner", "result_file_owner",
    )
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "matrix_generation", "reorder_generation", "preconditioner_generation",
            "iteration_generation", "residual_generation", "convergence_generation",
            "analysis_generation", "result_generation"))
        and all(identity.get(f"resolved_{field}") == identity.get(field) for field in mirrored)
        and len(shape) == 2 and shape[0] == shape[1] > 0
        and nnz >= shape[0] and nnz <= shape[0] * shape[1]
        and identity.get("reordering") in {"amd", "rcm", "metis"}
        and identity.get("preconditioner") in {"ilu0", "icc", "jacobi"}
        and iterations > 0 and len(residuals) == iterations + 1
        and all(math.isfinite(item) and item >= 0.0 for item in residuals)
        and residuals[0] > 0.0
        and all(right < left for left, right in zip(residuals, residuals[1:]))
        and math.isfinite(tolerance) and 0.0 < tolerance < 1.0
        and residuals[-1] <= tolerance * residuals[0]
        and identity.get("converged") is True
        and str(identity.get("analysis_owner", "")).startswith("analysis:")
        and str(identity.get("result_file_owner", "")).startswith("result-file:")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("solver_result_sha256", "")).lower()) is not None
        and identity.get("accepted_solver_result_sha256") == identity.get("solver_result_sha256")
    )


def _symmetry_plane_replay_identity_ok(run: dict) -> bool:
    identity = run.get(
        "symmetry_plane_location_normal_parity_sign_region_boundary_mesh_model_result_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("symmetry_generation", "")).strip()
    try:
        point = [float(item) for item in identity.get("plane_point_m", [])]
        normal = [float(item) for item in identity.get("plane_normal", [])]
        offset = float(identity.get("plane_offset_m"))
        sign = int(identity.get("field_sign"))
    except (TypeError, ValueError):
        return False
    mapping = identity.get("paired_region_mapping")
    boundaries = identity.get("boundary_assignment")
    mirrored = (
        "plane_point_m", "plane_normal", "plane_offset_m", "symmetry_parity",
        "field_sign", "paired_region_mapping", "boundary_assignment", "mesh_owner",
        "model_owner",
    )
    expected_sign = {"even": 1, "odd": -1}.get(identity.get("symmetry_parity"))
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "plane_generation", "normal_generation", "parity_generation",
            "region_generation", "boundary_generation", "mesh_generation",
            "model_generation", "result_generation"))
        and all(identity.get(f"resolved_{field}") == identity.get(field) for field in mirrored)
        and len(point) == len(normal) == 3
        and all(math.isfinite(item) for item in point + normal)
        and math.isclose(math.sqrt(sum(item * item for item in normal)), 1.0, rel_tol=1.0e-12, abs_tol=1.0e-12)
        and math.isclose(offset, sum(component * coordinate for component, coordinate in zip(normal, point)), rel_tol=1.0e-12, abs_tol=1.0e-15)
        and expected_sign is not None and sign == expected_sign
        and isinstance(mapping, dict) and bool(mapping)
        and all(str(left).strip() and str(right).strip() and left != right for left, right in mapping.items())
        and len(set(mapping.values())) == len(mapping)
        and isinstance(boundaries, list) and bool(boundaries)
        and all(isinstance(item, str) and item.strip() for item in boundaries)
        and len(set(boundaries)) == len(boundaries)
        and str(identity.get("mesh_owner", "")).startswith("mesh:")
        and str(identity.get("model_owner", "")).startswith("model:")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("symmetry_result_sha256", "")).lower()) is not None
        and identity.get("accepted_symmetry_result_sha256") == identity.get("symmetry_result_sha256")
    )


def _nonlinear_bh_replay_identity_ok(run: dict) -> bool:
    identity = run.get(
        "nonlinear_bh_iteration_relaxation_residual_branch_convergence_material_analysis_result_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("nonlinear_generation", "")).strip()
    try:
        relaxation = float(identity.get("relaxation_factor"))
        residuals = [float(item) for item in identity.get("residual_history", [])]
        iteration_count = int(identity.get("iteration_count"))
        tolerance = float(identity.get("relative_tolerance"))
    except (TypeError, ValueError):
        return False
    mirrored = (
        "bh_branch", "relaxation_factor", "residual_history", "iteration_count",
        "relative_tolerance", "converged", "material_owner", "analysis_owner",
    )
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "material_generation", "branch_generation", "iteration_generation",
                "relaxation_generation", "residual_generation",
                "convergence_generation", "owner_generation", "result_generation",
            )
        )
        and all(identity.get(f"resolved_{field}") == identity.get(field) for field in mirrored)
        and identity.get("bh_branch") == "ascending"
        and math.isfinite(relaxation) and 0.0 < relaxation <= 1.0
        and len(residuals) >= 2 and all(math.isfinite(item) and item >= 0.0 for item in residuals)
        and all(left > right for left, right in zip(residuals, residuals[1:]))
        and iteration_count == len(residuals) - 1
        and math.isfinite(tolerance) and tolerance > 0.0
        and residuals[-1] <= tolerance
        and identity.get("converged") is True
        and str(identity.get("material_owner", "")).startswith("material:")
        and str(identity.get("analysis_owner", "")).startswith("analysis:")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("nonlinear_result_sha256") or "")
        )
        and identity.get("accepted_nonlinear_result_sha256")
        == identity.get("nonlinear_result_sha256")
    )


def _mesh_region_material_replay_identity_ok(run: dict) -> bool:
    identity = run.get(
        "mesh_region_material_element_orientation_boundary_face_model_owner_result_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("mesh_region_generation", "")).strip()
    region_ids = identity.get("region_ids")
    material_map = identity.get("region_material_map")
    orientations = identity.get("element_orientation")
    face_sets = identity.get("boundary_face_sets")
    try:
        element_count = int(identity.get("element_count"))
    except (TypeError, ValueError):
        return False
    mirrored = (
        "region_ids", "region_material_map", "element_orientation",
        "boundary_face_sets", "element_count", "mesh_owner", "model_owner",
    )
    if (
        not isinstance(region_ids, list)
        or not isinstance(material_map, dict)
        or not isinstance(orientations, dict)
        or not isinstance(face_sets, dict)
    ):
        return False
    regions = [str(item) for item in region_ids]
    try:
        orientation_vectors = {
            str(region): [float(item) for item in vector]
            for region, vector in orientations.items()
        }
        faces = {
            str(name): [int(item) for item in values]
            for name, values in face_sets.items()
        }
    except (TypeError, ValueError):
        return False
    all_faces = [face for values in faces.values() for face in values]
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "region_generation", "material_generation", "orientation_generation",
                "boundary_generation", "element_generation", "mesh_generation",
                "model_generation", "result_generation",
            )
        )
        and all(identity.get(f"resolved_{field}") == identity.get(field) for field in mirrored)
        and bool(regions) and len(regions) == len(set(regions))
        and all(region.strip() for region in regions)
        and set(material_map) == set(regions)
        and all(str(material_map[region]).strip() for region in regions)
        and set(orientation_vectors) == set(regions)
        and all(
            len(vector) == 3
            and all(math.isfinite(item) for item in vector)
            and math.isclose(sum(item * item for item in vector), 1.0, rel_tol=1.0e-12, abs_tol=1.0e-12)
            for vector in orientation_vectors.values()
        )
        and bool(faces) and all(values for values in faces.values())
        and all(face > 0 for face in all_faces)
        and len(all_faces) == len(set(all_faces))
        and element_count > 0
        and str(identity.get("mesh_owner", "")).startswith("mesh:")
        and str(identity.get("model_owner", "")).startswith("model:")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("mesh_region_result_sha256") or "")
        )
        and identity.get("accepted_mesh_region_result_sha256")
        == identity.get("mesh_region_result_sha256")
    )


def _bem_panel_replay_identity_ok(run: dict) -> bool:
    identity = run.get(
        "bem_panel_normal_solidangle_singularquadrature_region_mesh_result_owner_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("bem_panel_generation", "")).strip()
    try:
        panel_ids = [int(item) for item in identity.get("panel_ids", [])]
        normals = [
            [float(item) for item in row] for row in identity.get("panel_normals", [])
        ]
        solid_angle = float(identity.get("solid_angle_sum_sr"))
        region_ids = [int(item) for item in identity.get("region_ids", [])]
    except (TypeError, ValueError):
        return False
    mirrored = (
        "panel_ids", "panel_normals", "normal_orientation", "solid_angle_sum_sr",
        "singular_quadrature_rule", "region_ids", "mesh_owner", "result_owner",
    )
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "normal_generation", "solidangle_generation",
                "quadrature_generation", "region_generation", "mesh_generation",
                "owner_generation", "result_generation",
            )
        )
        and len(panel_ids) >= 4
        and len(panel_ids) == len(set(panel_ids))
        and all(panel_id > 0 for panel_id in panel_ids)
        and len(normals) == len(panel_ids)
        and all(
            len(normal) == 3
            and all(math.isfinite(item) for item in normal)
            and math.isclose(
                sum(item * item for item in normal), 1.0,
                rel_tol=1.0e-12, abs_tol=1.0e-12,
            )
            for normal in normals
        )
        and identity.get("normal_orientation") == "outward"
        and math.isclose(solid_angle, 4.0 * math.pi, rel_tol=1.0e-12, abs_tol=1.0e-12)
        and identity.get("singular_quadrature_rule") in {"duffy_p1", "singular_gauss_p1"}
        and len(region_ids) == len(panel_ids)
        and all(region_id > 0 for region_id in region_ids)
        and all(identity.get(f"resolved_{field}") == identity.get(field) for field in mirrored)
        and str(identity.get("mesh_owner", "")).startswith("mesh:")
        and str(identity.get("result_owner", "")).startswith("result:")
        and re.fullmatch(
            r"[0-9a-f]{64}", str(identity.get("bem_panel_result_sha256") or "")
        )
        and identity.get("accepted_bem_panel_result_sha256")
        == identity.get("bem_panel_result_sha256")
    )


def _nonlinear_material_replay_identity_ok(run: dict) -> bool:
    identity = run.get(
        "nonlinear_material_iteration_order_relaxation_residual_branch_convergence_result_owner_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("nonlinear_material_generation", "")).strip()
    try:
        iteration_order = [int(item) for item in identity.get("iteration_order", [])]
        relaxation = [float(item) for item in identity.get("relaxation_factors", [])]
        residuals = [float(item) for item in identity.get("residual_history", [])]
        tolerance = float(identity.get("relative_tolerance"))
    except (TypeError, ValueError):
        return False
    branches = identity.get("constitutive_branches")
    mirrored = (
        "iteration_order", "relaxation_factors", "residual_history",
        "constitutive_branches", "relative_tolerance", "converged", "result_owner",
    )
    count = len(iteration_order)
    return (
        bool(generation)
        and all(
            identity.get(key) == generation
            for key in (
                "iteration_generation", "relaxation_generation",
                "residual_generation", "branch_generation",
                "convergence_generation", "owner_generation", "result_generation",
            )
        )
        and count >= 3
        and iteration_order == list(range(count))
        and len(relaxation) == count
        and all(math.isfinite(item) and 0.0 < item <= 1.0 for item in relaxation)
        and len(residuals) == count
        and all(math.isfinite(item) and item >= 0.0 for item in residuals)
        and all(right <= left for left, right in zip(residuals, residuals[1:]))
        and isinstance(branches, list)
        and len(branches) == count
        and branches[0] == "initial"
        and all(branch in {"ascending", "descending"} for branch in branches[1:])
        and math.isfinite(tolerance)
        and tolerance > 0.0
        and residuals[-1] <= tolerance
        and identity.get("converged") is True
        and all(identity.get(f"resolved_{field}") == identity.get(field) for field in mirrored)
        and str(identity.get("result_owner", "")).startswith("result:")
        and re.fullmatch(
            r"[0-9a-f]{64}",
            str(identity.get("nonlinear_material_result_sha256") or ""),
        )
        and identity.get("accepted_nonlinear_material_result_sha256")
        == identity.get("nonlinear_material_result_sha256")
    )


def _v43_scalar_potential_identity_ok(run: dict) -> bool:
    identity = run.get(
        "scalarpotential_gauge_body_topology_region_interface_normal_solution_owner_result_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("scalarpotential_generation", "")).strip()
    try:
        topology = [int(item) for item in identity.get("body_topology_ids", [])]
        replayed_topology = [int(item) for item in identity.get("replayed_body_topology_ids", [])]
    except (TypeError, ValueError):
        return False
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "gauge_generation", "topology_generation", "region_generation",
            "interface_generation", "normal_generation", "solution_generation",
            "owner_generation", "result_generation"))
        and identity.get("gauge_reference") == 0.0
        and identity.get("replayed_gauge_reference") == identity.get("gauge_reference")
        and len(topology) >= 3 and topology == replayed_topology and all(item > 0 for item in topology)
        and identity.get("region_interface") == "air/steel"
        and identity.get("replayed_region_interface") == identity.get("region_interface")
        and identity.get("normal_convention") == "outward"
        and identity.get("replayed_normal_convention") == identity.get("normal_convention")
        and str(identity.get("solution_owner", "")).startswith("solution:")
        and identity.get("replayed_solution_owner") == identity.get("solution_owner")
        and str(identity.get("model_owner", "")).startswith("model:")
        and identity.get("replayed_model_owner") == identity.get("model_owner")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("scalarpotential_result_sha256") or ""))
        and identity.get("accepted_scalarpotential_result_sha256") == identity.get("scalarpotential_result_sha256")
    )


def _v43_virtual_displacement_identity_ok(run: dict) -> bool:
    identity = run.get(
        "virtualdisplacement_force_step_convergence_reference_result_owner_identity"
    )
    if identity is None:
        return True
    if not isinstance(identity, dict):
        return False
    generation = str(identity.get("virtualdisplacement_generation", "")).strip()
    try:
        direction = [float(item) for item in identity.get("displacement_direction", [])]
        steps = [float(item) for item in identity.get("perturbation_steps_m", [])]
        energies = [float(item) for item in identity.get("energy_samples_j", [])]
        residuals = [float(item) for item in identity.get("convergence_residuals", [])]
    except (TypeError, ValueError):
        return False
    return (
        bool(generation)
        and all(identity.get(key) == generation for key in (
            "direction_generation", "step_generation", "energy_generation",
            "convergence_generation", "reference_generation", "solution_generation",
            "owner_generation", "result_generation"))
        and len(direction) == 3 and all(math.isfinite(item) for item in direction)
        and math.isclose(sum(item * item for item in direction), 1.0, rel_tol=1.0e-12, abs_tol=1.0e-12)
        and identity.get("replayed_displacement_direction") == direction
        and len(steps) == len(energies) == len(residuals) >= 3
        and all(math.isfinite(item) and item > 0.0 for item in steps)
        and all(left < right for left, right in zip(steps, steps[1:]))
        and identity.get("replayed_perturbation_steps_m") == steps
        and all(math.isfinite(item) for item in energies)
        and identity.get("replayed_energy_samples_j") == energies
        and all(math.isfinite(item) and item >= 0.0 for item in residuals)
        and all(right <= left for left, right in zip(residuals, residuals[1:]))
        and identity.get("replayed_convergence_residuals") == residuals
        and str(identity.get("reference_geometry", "")).startswith("geometry:")
        and identity.get("replayed_reference_geometry") == identity.get("reference_geometry")
        and str(identity.get("solution_owner", "")).startswith("solution:")
        and identity.get("replayed_solution_owner") == identity.get("solution_owner")
        and str(identity.get("result_owner", "")).startswith("result:")
        and identity.get("replayed_result_owner") == identity.get("result_owner")
        and re.fullmatch(r"[0-9a-f]{64}", str(identity.get("virtualdisplacement_result_sha256") or ""))
        and identity.get("accepted_virtualdisplacement_result_sha256") == identity.get("virtualdisplacement_result_sha256")
    )
