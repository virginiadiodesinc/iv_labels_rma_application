import os
from flask import Blueprint, request, render_template, current_app, jsonify
from app.db import JB2_queries as jb2
from app.services import doc_index


jb2_bp = Blueprint("jb2", __name__)

@jb2_bp.get("/search_jb2_components/")
def search_jb2_components():
	"""Searches JB2 components (ie built parts)
	
	This function searches JB2 for all built components including the string entered in the BOM search field.
	This is effectively for search suggestions/auto-complete.

	@return search-suggestion-results Return value of type (template partial)
	"""
	component_name = request.args.get("component-name")
	results = jb2.get_Build_Name_List(component_name)
	
	return render_template("partials/search/search-suggestion-results.html", search_results=results)

@jb2_bp.get("/search_jb2_parts/")
def search_jb2_parts():
	"""Searches JB2 parts
	
	This function searches JB2 for all parts including the string entered in the BOM search field and the type entered via the dropdown.
	This is effectively for search suggestions/auto-complete.

	@return search-suggestion-results Return value of type (template partial)
	"""
	part_name = request.args.get("searched-part-name")
	part_type = request.args.get("searched-part-type")
	results = jb2.get_part_list(part_name, part_type)
	
	return render_template("partials/search/search-suggestion-results.html", search_results=results)


@jb2_bp.get("/get_individual_jb2_part_info/")
def get_individual_jb2_part_info():
	"""Searches JB2 parts
	
	This function searches JB2 for all parts including the string entered in the BOM search field and the type entered via the dropdown.
	This is effectively for search suggestions/auto-complete.

	@return search-suggestion-results Return value of type (template partial)
	"""
	part_name = request.args.get("searched-part-name")
	part = jb2.get_part_info(part_name)
	print(part)
	
	return render_template("partials/search/searched-part-list.html", searched_part=part)

@jb2_bp.get("/get_jb2_bom_from_build_name/")
def get_jb2_bom_from_build_name():
	"""Populates a JB2 BOM from a given build name
	
	This function generates all parts (and sub-parts in case this build has a PB2) for a given component in JB2.
	It will populate a list of all parts in any build and sub-build.

	@return bom-list Return value of type (template partial)
	"""
	build_name = request.args.get("component-name")
	parts = jb2.get_BOM(build_name)
	sub_parts = []

	for part in parts[:]:
		if part["part_type"] == "COMPONENT":
			parts.remove(part)
			sub_part = {
				"name": part["part_name"],
				"sub_parts": jb2.get_BOM(part["part_name"])
			}
			sub_parts.append(sub_part)
		if part["part_type"] == "BLOCK":
			parts.remove(part)

	for sub_part_entry in sub_parts[:]:
		for sub_part in sub_part_entry["sub_parts"]:
			if sub_part["part_type"] == "BLOCK":
				sub_part_entry["sub_parts"].remove(sub_part)

	for index, sub_part in enumerate(sub_parts):
		sub_part["starting_index"] = len(parts)
		if (index > 0):
			sub_part["starting_index"] += len(sub_parts[index-1]["sub_parts"])

	associated_doc_names = jb2.get_associated_files(build_name)
	doc_paths = []

	for doc_name in associated_doc_names:
		doc_path = doc_index.get_file_path_from_doc_name(doc_name, current_app.config["doc_001_table"])
		doc_paths.append(doc_path)

	doc_paths = [path for path in doc_paths if path is not None]

	return render_template("partials/search/bom-parts-list.html", build_name=build_name, bom_parts=parts, sub_parts=sub_parts, doc_paths=doc_paths)


@jb2_bp.get("/search_part_lots/")
def search_part_lots():
	"""Searches for all existing lots of a given part in JB2
	
	This function searches and lists (in the lot-input dropdown) all lots that exist for a part in JB2.

	@return lot-input Return value of type (template partial)
	"""
	part = request.args.get("part")
	lot = request.args.get("lot", "")
	lot_list = jb2.get_Lots(part)

	return render_template("partials/build-page/lot-input.html", lot_list=lot_list, current_lot=lot)


@jb2_bp.route("/open_file", methods=["POST"])
def open_file():
	path = (request.get_json() or {}).get("path")
	if not path:
		return jsonify(ok=False, error="No path given"), 400

	if not os.path.exists(path):
		return jsonify(ok=False, error=f"File not found: {path}"), 404

	ALLOWED_EXTS = {".xlsx", ".xls", ".xlsm", ".csv", ".pdf"}

	if os.path.splitext(path)[1].lower() not in ALLOWED_EXTS:
		return jsonify(ok=False, error="File type not allowed"), 400

	try:
		os.startfile(path)
	except OSError as e:
		return jsonify(ok=False, error=str(e)), 500

	return jsonify(ok=True)