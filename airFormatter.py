import pandas as pd, streamlit as st, re, datetime
from datetime import datetime, timedelta
import json
import streamlit.components.v1 as components
from decimal import Decimal
from theme import inject_theme
from email_tab import render_email_formatter

with open('json/classMap.json', 'r') as f:
	CABIN_CLASS_MAPPING = json.load(f)

with open('json/airlines.json', 'r') as f:
	airlines = json.load(f)

with open('json/airport_codes.json', 'r') as f:
	airport_codes = json.load(f)

current_year = datetime.now().year

#append year based on derived date from df - needed for sked from air dept
def adjust_date(x):
	current_date = datetime.now()
	
	# Convert the DDMMM part into a date with current year
	date_with_current_year = pd.to_datetime(f"{x}{current_year}", format='%d%b%Y')
	
	# If the date is already past the current date, append next year
	if date_with_current_year < current_date:
		return f"{x}{current_year + 1}"
	else:
		return f"{x}{current_year}"

def get_cabin_class(airline_code, booking_class):
	airline_code = airline_code.upper()
	booking_class = booking_class.upper()

	# Default to Economy if airline not found
	if airline_code not in CABIN_CLASS_MAPPING:
		return "AIRLINE NOT FOUND"
	
	airline_mapping = CABIN_CLASS_MAPPING[airline_code]
	
	for cabin_class, booking_classes in airline_mapping.items():
		class_list = [cls.strip() for cls in booking_classes.split(',') if cls.strip()]
		if booking_class in class_list:
			return cabin_class
	
	return "NOT FOUND"

def convert_ampm_to_24hr(time_str):
	"""
	Convert Amadeus AM/PM format to 24-hour HH:MM format
	Examples: '210P' -> '14:10', '920A' -> '09:20', '1235P' -> '12:35'
	"""
	period = time_str[-1]  # 'A' or 'P'
	time_digits = time_str[:-1]  # Remove the A/P
	
	# Pad with leading zeros to make it 4 digits (HHMM)
	time_digits = time_digits.zfill(4)
	
	hour = int(time_digits[:2])
	minute = time_digits[2:]
	
	# Convert to 24-hour format
	if period == 'P' and hour != 12:
		hour += 12
	elif period == 'A' and hour == 12:
		hour = 0
	
	return f"{hour:02d}:{minute}"

SCHEDULE_SOURCES = [
	'Tropics',
	'Air Department',
	'AMADEUS',
	'AMADEUS - UNCONFIRMED',
	'AMADEUS - HELD FLIGHTS (RTIM)',
	'AMADEUS - FXD FARE DISPLAY',
	'GOLD MEDAL - ITINERARY PAGE',
	'GOLD MEDAL - QUOTE SCREEN',
	'Right Rez',
]

# Two-step source picker: the first control shows these groups in this order; groups with several
# variants show a second picker. Values are the existing SCHEDULE_SOURCES strings (parsers key off them).
LONGITUDE_GROUP = 'Longitude/RightRez'

SOURCE_GROUPS = {
	'Tropics': ['Tropics'],
	LONGITUDE_GROUP: ['Right Rez'],
	'Air Department': ['Air Department'],
	'Amadeus': [
		'AMADEUS',
		'AMADEUS - UNCONFIRMED',
		'AMADEUS - HELD FLIGHTS (RTIM)',
		'AMADEUS - FXD FARE DISPLAY'],
	'AUS/NZ': [
		'GOLD MEDAL - ITINERARY PAGE',
		'GOLD MEDAL - QUOTE SCREEN'],
}

# One-line help shown under the picker for the selected system
SOURCE_GROUP_HELP = {
	'Tropics': 'Schedules copied from the Tropics UI',
	LONGITUDE_GROUP: 'Air Schedules related to Uniworld and their Reservation Systems',
	'Air Department': 'Schedules emailed to you from an Air Department Agent',
	'Amadeus': 'Meant for schedules taken directly from Amadeus GDS.<br>Use AIR DEPARTMENT if the schedule was emailed to you by an Air Dept Agent',
	'AUS/NZ': 'Gold Medal schedules, used for Australia and New Zealand',
}

# Neutral info icon (inline SVG) for the helper callout
INFO_ICON_SVG = (
	'<svg class="source-help-icon" viewBox="0 0 256 256" aria-hidden="true">'
	'<circle cx="128" cy="128" r="104" fill="none" stroke="currentColor" stroke-width="20"/>'
	'<line x1="128" y1="120" x2="128" y2="184" stroke="currentColor" stroke-width="20" stroke-linecap="round"/>'
	'<circle cx="128" cy="80" r="12" fill="currentColor"/></svg>')

def source_help_html(group):
	return f'<div class="source-help">{INFO_ICON_SVG}<span>{SOURCE_GROUP_HELP[group]}</span></div>'

# Friendlier display names for the second picker (values stay as the SCHEDULE_SOURCES strings)
SOURCE_VARIANT_LABELS = {
	'AMADEUS': 'Amadeus',
	'AMADEUS - UNCONFIRMED': 'Amadeus - Unconfirmed',
	'AMADEUS - HELD FLIGHTS (RTIM)': 'Amadeus - Held flights (RTIM)',
	'AMADEUS - FXD FARE DISPLAY': 'Amadeus - Fare display (FXD)',
	'GOLD MEDAL - ITINERARY PAGE': 'Gold Medal - Itinerary page',
	'GOLD MEDAL - QUOTE SCREEN': 'Gold Medal - Quote screen',
}

def format_airdept_flights(text):
	air_dept_pattern = r'^\s*([A-Za-z]{2}\d{1,5})\s+([A-Za-z])\s+([A-Za-z]+(?:\s[A-Za-z]+)*)\s+([A-Za-z]{3})\s+([A-Za-z]{3})\s+([0-9]{2}[A-Za-z]{3})\s+([0-9]{4})\s+([0-9]{2}[A-Za-z]{3})\s+([0-9]{4})\s+([A-Za-z]{2})\s+(?:0\s+)?([A-Za-z\s]+)\s*$'
	flights = text.replace(",",'').strip().split("\n")
	schedule = []

	for index, item in enumerate(flights):
		match = re.match(air_dept_pattern, item)
		if match:
			flight_info = match.groups()
			schedule.append(flight_info)
		
	df = pd.DataFrame(schedule, columns=[
		'Flight No', 
		'Bkg Class',
		'Cabin Class',
		'From',
		'To',
		'Dep Date',
		'Dep Time',
		'Arr Date',
		'Arr Time',
		'CODE',
		'Operating Airlines'])
	
	if df.empty:
		raise ValueError("No flights were recognised. Check the schedule source selected matches the text pasted.")
	df['Airline'] = df['Flight No'].astype(str).str[:2]
	df['Flight Number'] = df['Flight No'].astype(str).str[2:]
	# Convert to datetime, add current year if no year is provided
	df['Dep Date'] = pd.to_datetime(df['Dep Date'].apply(lambda x: adjust_date(x) if len(x) == 5 else x), format='%d%b%Y')
	df['Dep Date'] = df['Dep Date'].dt.strftime('%d-%b-%Y')
	df['Arr Date'] = pd.to_datetime(df['Arr Date'].apply(lambda x: adjust_date(x) if len(x) == 5 else x), format='%d%b%Y')
	df['Arr Date'] = df['Arr Date'].dt.strftime('%d-%b-%Y')
	df['Dep Time'] = df['Dep Time'].apply(lambda x: f"{str(x).zfill(4)[:2]}:{str(x).zfill(4)[2:]}")
	df['Arr Time'] = df['Arr Time'].apply(lambda x: f"{str(x).zfill(4)[:2]}:{str(x).zfill(4)[2:]}")
		
	column_order = [
		'Flight No',
		'Airline',
		'Flight Number',
		'From',
		'Dep Date',
		'Dep Time',
		'To',
		'Arr Date',
		'Arr Time',
		'Cabin Class', 
		'Operating Airlines']
	
	df = df[column_order]
	df['Operating Airlines'] = df['Operating Airlines'].apply(lambda x: airlines.get(x, x))
	return df

def format_tropics_flights(text):
	tropics_pattern = r'^\s*([A-Za-z]{2}\d{1,5})\s+([A-Za-z])\s+([A-Za-z]{3})\s+([A-Za-z]{3})\s+(\d{2}-[A-Za-z]{3}-\d{4})\s+(\d{2}:\d{2})\s+(\d{2}-[A-Za-z]{3}-\d{4})\s+(\d{2}:\d{2})\s+([A-Za-z]+(?:\s(?!non\s)[A-Za-z]+)?)\s+((?:non\s+stop|[A-Za-z\s]+))\s+(\d{1,2}[hH]\s*\d{1,2}[mM]|\d{1,2}[mM])\s+([A-Za-z\s\-]+)\s*$'
	flights = text.strip().split("\n")
	schedule = []
	for index, item in enumerate(flights):
		# Check if the current item is the first (index 0)
		if index == 0:
			# Split the item based on spaces
			parts = item.split()
			parts = parts[:-3]
			item = ' '.join(parts)

		match = re.match(tropics_pattern, item)
		if match:
			flight_info = match.groups()
			schedule.append(flight_info)
			
	df = pd.DataFrame(schedule, columns=[
		'Flight No',
		'Bkg Class',
		'From',
		'To',
		'Dep Date',
		'Dep Time',
		'Arr Date',
		'Arr Time',
		'Cabin Class', 
		'Transit Stops',
		'Layover Time',
		'Operating Airlines'])
	
	df['Airline'] = df['Flight No'].astype(str).str[:2]
	df['Flight Number'] = df['Flight No'].astype(str).str[2:]
	df['DepDate'] = pd.to_datetime(df['Dep Date'], format='%d-%b-%Y')
	df['ArrDate'] = pd.to_datetime(df['Arr Date'], format='%d-%b-%Y')

	# Iterate through rows and compare with previous row
	for index in range(len(df) - 1):
		# Calculate the time difference between the current row's 'Arr Date' and the previous row's 'Arr Date'
		date_diff = (df.at[index+1, 'ArrDate'] - df.at[index, 'ArrDate'])
		date_diff = abs(date_diff)
		if date_diff > pd.Timedelta(days=1):
			df.at[index, 'Layover Time'] = ''  # or np.nan
	if df.empty:
		raise ValueError("No flights were recognised. Check the schedule source selected matches the text pasted.")
	df.at[df.index[-1], 'Layover Time'] = ''  # or np.nan
		
	column_order = [
		'Flight No',
		'Airline',
		'Flight Number',
		'From',
		'Dep Date',
		'Dep Time',
		'To',
		'Arr Date',
		'Arr Time',
		'Cabin Class', 
		'Transit Stops',
		'Layover Time',
		'Operating Airlines']
	df = df[column_order]
	return df

def format_amadeus(text, get_flag):
	if get_flag:
		# regex pattern for GET Schedules
		amadeus_pattern = r'^\s*(\d{1,2})\s+([A-Za-z]{2}\s?\d{1,5})\s+([A-Za-z])\s+(\d{2}[A-Z]{3})\s+(\d\*)?([A-Z]{6})\s+([A-Z]{2}\d)\s+(\d{1,4}[AP])\s?(\d{1,4}[AP])\s+(\d{2}[A-Z]{3})\s+([A-Z])\s+([A-Z]{2})/([A-Z0-9]+)\s*$'
	else:
		amadeus_pattern = r'^\s*(\d{1,2})\s+([A-Za-z]{2}\s?\d{1,5})\s+([A-Za-z])\s+(\d{2}[A-Z]{3})\s+(\d[ *])?([A-Z]{6})\s+([A-Z]{2}\d)\s+(\d{4})\s+(\d{4})\s+(\d{2}[A-Z]{3})\s+([A-Z])\s+([A-Z]{2})/([A-Z0-9]+)\s*$'
	
	lines = text.strip().split("\n")
	schedule = []
	operating_airline = None
	
	for line in lines:
		# Check if this is an "OPERATED BY" line
		if "OPERATED BY" in line:
			operating_airline = line.strip().replace("OPERATED BY ", "")
			# Apply to the last flight added to schedule
			if schedule:
				# Update the last flight's operating airline
				last_flight = list(schedule[-1])
				last_flight[11] = operating_airline  # Index 11 is Operating Airlines
				schedule[-1] = tuple(last_flight)
			continue
		
		match = re.match(amadeus_pattern, line)
		if match:
			segment_num, flight_no, bkg_class, dep_date, day_indicator, route, status, dep_time, arr_time, arr_date, airline, eticket, fare_basis = match.groups()
			
			# Remove whitespace from flight number
			flight_no = flight_no.replace(' ','')
			
			# Extract origin and destination from the 6-letter route code
			origin = route[:3]
			destination = route[3:]
			
			current_year = datetime.now().year
			dep_date_obj = datetime.strptime(f"{dep_date}{current_year + 1}", "%d%b%Y")
			arr_date_obj = datetime.strptime(f"{arr_date}{current_year + 1}", "%d%b%Y")
			
			# Format dates
			dep_date_formatted = dep_date_obj.strftime("%d-%b-%Y")
			arr_date_formatted = arr_date_obj.strftime("%d-%b-%Y")
			
			if get_flag:
				# Convert AM/PM format to 24-hour HH:MM
				dep_time_formatted = convert_ampm_to_24hr(dep_time)
				arr_time_formatted = convert_ampm_to_24hr(arr_time)
			else:
				# Format times from HHMM to HH:MM
				dep_time_formatted = f"{dep_time[:2]}:{dep_time[2:]}"
				arr_time_formatted = f"{arr_time[:2]}:{arr_time[2:]}"
			
			# Determine cabin class from booking class (you may need to adjust this logic)
			cabin_class = get_cabin_class(flight_no[:2], bkg_class)
			
			flight_info = (
				flight_no,
				bkg_class,
				origin,
				destination,
				dep_date_formatted,
				dep_time_formatted,
				arr_date_formatted,
				arr_time_formatted,
				cabin_class,
				"non stop",
				"",
				flight_no[:2]  # Default to airline code
			)
			schedule.append(flight_info)
			operating_airline = None  # Reset after use
	
	df = pd.DataFrame(schedule, columns=[
		'Flight No',
		'Bkg Class',
		'From',
		'To',
		'Dep Date',
		'Dep Time',
		'Arr Date',
		'Arr Time',
		'Cabin Class', 
		'Transit Stops',
		'Layover Time',
		'Operating Airlines'])
	
	df['Airline'] = df['Flight No'].astype(str).str[:2]
	df['Flight Number'] = df['Flight No'].astype(str).str[2:]
	df['DepDate'] = pd.to_datetime(df['Dep Date'], format='%d-%b-%Y')
	df['ArrDate'] = pd.to_datetime(df['Arr Date'], format='%d-%b-%Y')
	
	# Calculate layover times between consecutive flights
	for index in range(len(df) - 1):
		current_arrival = pd.to_datetime(df.at[index, 'Arr Date'] + ' ' + df.at[index, 'Arr Time'])
		next_departure = pd.to_datetime(df.at[index + 1, 'Dep Date'] + ' ' + df.at[index + 1, 'Dep Time'])
		
		time_diff = next_departure - current_arrival
		
		# If layover is more than 24 hours, it's likely a separate trip segment
		if time_diff > pd.Timedelta(days=1):
			df.at[index, 'Layover Time'] = ''
		else:
			# Format layover time as "Xh Ym"
			hours = int(time_diff.total_seconds() // 3600)
			minutes = int((time_diff.total_seconds() % 3600) // 60)
			if hours > 0:
				df.at[index, 'Layover Time'] = f"{hours}h {minutes}m"
			else:
				df.at[index, 'Layover Time'] = f"{minutes}m"
	
	if df.empty:
		raise ValueError("No flights were recognised. Check the schedule source selected matches the text pasted.")
	df.at[df.index[-1], 'Layover Time'] = ''  # Last flight has no layover
	
	column_order = [
		'Flight No',
		'Airline',
		'Flight Number',
		'From',
		'Dep Date',
		'Dep Time',
		'To',
		'Arr Date',
		'Arr Time',
		'Cabin Class', 
		'Transit Stops',
		'Layover Time',
		'Operating Airlines']
	df = df[column_order]
	df['Operating Airlines'] = df['Operating Airlines'].apply(lambda x: airlines.get(x, x))
	return df

def format_amadeus_unconfirmed(text):
	amadeus_pattern = r"^\s*(\d{1,2})\s+([A-Z]{2}\s?\d{1,5})\s+([A-Z])\s+(\d{2}[A-Z]{3})\s+(\d+\*?)?\s*([A-Z0-9]{6})\s+([A-Z]{2}\d)\s+(\d{4})\s+(\d{4})\s+(\d{2}[A-Z]{3})\s+([A-Z])\s+([A-Z0-9]+)\s+([A-Z0-9]{2,3})?\s*([A-Z]{1,2})?\s*$"
	
	lines = text.strip().split("\n")

	filtered_lines = []
	for line in lines:
		# Check if line matches the pattern
		if re.match(amadeus_pattern, line):
			filtered_lines.append(line)
		# Or if it starts with "OPERATED BY" and doesn't contain "SUBSIDIARY/FRANCHISE"
		elif line.strip().startswith("OPERATED BY") and "SUBSIDIARY/FRANCHISE" not in line:
			filtered_lines.append(line)
		
	schedule = []
	operating_airline = None

	for line in filtered_lines:
		if "OPERATED BY" in line:
			operating_airline = line.strip().replace("OPERATED BY ", "")
			# Apply to the last flight added to schedule
			if schedule:
				# Update the last flight's operating airline
				last_flight = list(schedule[-1])
				last_flight[11] = operating_airline  # Index 11 is Operating Airlines
				schedule[-1] = tuple(last_flight)
			continue
		
		match = re.match(amadeus_pattern, line)
		if match:
			segment_num, flight_no, bkg_class, dep_date, day_indicator, route, status, dep_time, arr_time, arr_date, eticket, zero, fare_basis, letters = match.groups()
			
			# Remove whitespace from flight number
			flight_no = flight_no.replace(' ','')
			
			# Extract origin and destination from the 6-letter route code
			origin = route[:3]
			destination = route[3:]
			
			current_date = datetime.now()
			current_year = datetime.now().year

			# Try with current year first
			dep_date_obj = datetime.strptime(f"{dep_date}{current_year}", "%d%b%Y")
			
			if dep_date_obj < current_date:
				dep_date_obj = datetime.strptime(f"{dep_date}{current_year + 1}", "%d%b%Y")
			
			arr_date_obj = datetime.strptime(f"{arr_date}{current_year}", "%d%b%Y")
			
			if arr_date_obj < current_date:
				arr_date_obj = datetime.strptime(f"{arr_date}{current_year + 1}", "%d%b%Y")

			# Format dates
			dep_date_formatted = dep_date_obj.strftime("%d-%b-%Y")
			arr_date_formatted = arr_date_obj.strftime("%d-%b-%Y")

			# Format times from HHMM to HH:MM
			dep_time_formatted = f"{dep_time[:2]}:{dep_time[2:]}"
			arr_time_formatted = f"{arr_time[:2]}:{arr_time[2:]}" 
			
			# Determine cabin class from booking class (you may need to adjust this logic)
			cabin_class = get_cabin_class(flight_no[:2], bkg_class)
			
			flight_info = (
				flight_no,
				bkg_class,
				origin,
				destination,
				dep_date_formatted,
				dep_time_formatted,
				arr_date_formatted,
				arr_time_formatted,
				cabin_class,
				"non stop",
				"",
				flight_no[:2]  # Default to airline code
			)
			schedule.append(flight_info)
			operating_airline = None  # Reset after use
	
	df = pd.DataFrame(schedule, columns=[
		'Flight No',
		'Bkg Class',
		'From',
		'To',
		'Dep Date',
		'Dep Time',
		'Arr Date',
		'Arr Time',
		'Cabin Class', 
		'Transit Stops',
		'Layover Time',
		'Operating Airlines'])
	
	df['Airline'] = df['Flight No'].astype(str).str[:2]
	df['Flight Number'] = df['Flight No'].astype(str).str[2:]
	df['DepDate'] = pd.to_datetime(df['Dep Date'], format='%d-%b-%Y')
	df['ArrDate'] = pd.to_datetime(df['Arr Date'], format='%d-%b-%Y')
	
	# Calculate layover times between consecutive flights
	for index in range(len(df) - 1):
		current_arrival = pd.to_datetime(df.at[index, 'Arr Date'] + ' ' + df.at[index, 'Arr Time'])
		next_departure = pd.to_datetime(df.at[index + 1, 'Dep Date'] + ' ' + df.at[index + 1, 'Dep Time'])
		
		time_diff = next_departure - current_arrival
		
		# If layover is more than 24 hours, it's likely a separate trip segment
		if time_diff > pd.Timedelta(days=1):
			df.at[index, 'Layover Time'] = ''
		else:
			# Format layover time as "Xh Ym"
			hours = int(time_diff.total_seconds() // 3600)
			minutes = int((time_diff.total_seconds() % 3600) // 60)
			if hours > 0:
				df.at[index, 'Layover Time'] = f"{hours}h {minutes}m"
			else:
				df.at[index, 'Layover Time'] = f"{minutes}m"
	
	if df.empty:
		raise ValueError("No flights were recognised. Check the schedule source selected matches the text pasted.")
	df.at[df.index[-1], 'Layover Time'] = ''  # Last flight has no layover
	
	column_order = [
		'Flight No',
		'Airline',
		'Flight Number',
		'From',
		'Dep Date',
		'Dep Time',
		'To',
		'Arr Date',
		'Arr Time',
		'Cabin Class', 
		'Transit Stops',
		'Layover Time',
		'Operating Airlines']
	df = df[column_order]
	df['Operating Airlines'] = df['Operating Airlines'].apply(lambda x: airlines.get(x, x))
	return df

# ---------------------------------------------------------------------------
# Shared helpers for the newer parsers (Amadeus RTIM / FXD, Gold Medal)
# ---------------------------------------------------------------------------
SCHEDULE_COLUMNS = [
	'Flight No',
	'Bkg Class',
	'From',
	'To',
	'Dep Date',
	'Dep Time',
	'Arr Date',
	'Arr Time',
	'Cabin Class',
	'Transit Stops',
	'Layover Time',
	'Operating Airlines']

OUTPUT_COLUMN_ORDER = [
	'Flight No',
	'Airline',
	'Flight Number',
	'From',
	'Dep Date',
	'Dep Time',
	'To',
	'Arr Date',
	'Arr Time',
	'Cabin Class',
	'Transit Stops',
	'Layover Time',
	'Operating Airlines']

DATE_FMT = '%d-%b-%Y'

def format_duration(delta):
	"""timedelta -> 'Xh Ym' (or 'Ym' when under an hour), matching the other parsers."""
	total_minutes = int(delta.total_seconds() // 60)
	hours, minutes = divmod(total_minutes, 60)
	return f"{hours}h {minutes}m" if hours > 0 else f"{minutes}m"

def resolve_ddmmm_dates(ddmmm_list):
	"""
	Resolve year-less dates (e.g. '19FEB') into datetimes.
	The first date is the next occurrence on/after today; each later date is the next
	occurrence on/after the previous one, so itineraries crossing New Year roll correctly.
	"""
	floor = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
	resolved = []
	for ddmmm in ddmmm_list:
		for year in range(floor.year, floor.year + 5):
			try:
				candidate = datetime.strptime(f"{ddmmm.title()}{year}", "%d%b%Y")
			except ValueError:
				continue  # e.g. 29FEB in a non-leap year
			if candidate >= floor:
				break
		else:
			raise ValueError(f"Could not work out a valid date for '{ddmmm}'")
		resolved.append(candidate)
		floor = candidate
	return resolved

def build_schedule_df(rows, stopovers=None):
	"""
	Turn a list of 12-tuples (see SCHEDULE_COLUMNS) into the standard output DataFrame.
	stopovers: optional list of layover strings supplied by the source (blank = none).
	When omitted, layovers are calculated from the arrival/next departure times.
	"""
	if not rows:
		raise ValueError("No flights were recognised. Check the schedule source selected matches the text pasted.")

	df = pd.DataFrame(rows, columns=SCHEDULE_COLUMNS)
	df['Airline'] = df['Flight No'].astype(str).str[:2]
	df['Flight Number'] = df['Flight No'].astype(str).str[2:]

	if stopovers is not None:
		layovers = list(stopovers)
	else:
		arrivals = pd.to_datetime(df['Arr Date'] + ' ' + df['Arr Time'], format=f'{DATE_FMT} %H:%M')
		departures = pd.to_datetime(df['Dep Date'] + ' ' + df['Dep Time'], format=f'{DATE_FMT} %H:%M')
		layovers = [''] * len(df)
		for i in range(len(df) - 1):
			gap = departures[i + 1] - arrivals[i]
			# Only a connection if the next flight leaves from where the last one landed, within 24h.
			# Anything else is a separate trip segment (e.g. the return, or a surface gap).
			if df.at[i, 'To'] == df.at[i + 1, 'From'] and timedelta(0) <= gap <= timedelta(days=1):
				layovers[i] = format_duration(gap)
	df['Layover Time'] = layovers
	df['Operating Airlines'] = df['Operating Airlines'].apply(lambda x: airlines.get(x, x))
	return df[OUTPUT_COLUMN_ORDER]

def clean_pasted_text(text):
	"""Normalise line endings and non-breaking spaces (common when copying from web pages / Word)."""
	return text.replace('\r', '').replace('\xa0', ' ')

def hhmm_to_colon(t):
	return f"{t[:2]}:{t[2:]}"

# ---------------------------------------------------------------------------
# Amadeus - held / sold flights (RTIM)
# ---------------------------------------------------------------------------
# e.g.  "  1  SQ 202 N 19FEB 5 WSISIN HK1          2355 0505+1 *1A/E*"
#       "  2  SQ 308 N 20FEB 6 SINLHR HK1       3  0900 1520   *1A/E*"   (3 = terminal)
AMADEUS_RTIM_PATTERN = re.compile(
	r'^\s*\d{1,2}\s+'                      # segment number
	r'([A-Z0-9]{2})\s?(\d{1,4})\s+'        # airline, flight number
	r'([A-Z])\s+'                          # booking class
	r'(\d{2}[A-Z]{3})\s+'                  # departure date
	r'(?:\d\s+)?'                          # day of week
	r'([A-Z]{3})([A-Z]{3})\s+'             # origin + destination
	r'[A-Z]{2}\d+\s+'                      # status (HK1)
	r'(?:[A-Z0-9]{1,2}\s+)?'               # optional terminal
	r'(\d{4})\s+(\d{4})(?:\+(\d))?'        # dep time, arr time, +N days
)

def format_amadeus_rtim(text):
	rows = []
	for line in clean_pasted_text(text).split('\n'):
		m = AMADEUS_RTIM_PATTERN.match(line)
		if m:
			rows.append(m.groups())
	if not rows:
		return build_schedule_df([])

	dep_dates = resolve_ddmmm_dates([r[3] for r in rows])
	schedule = []
	for (airline, number, bkg_class, _, origin, dest, dep_time, arr_time, plus_days), dep_date in zip(rows, dep_dates):
		arr_date = dep_date + timedelta(days=int(plus_days or 0))
		schedule.append((
			f"{airline}{number}",
			bkg_class,
			origin,
			dest,
			dep_date.strftime(DATE_FMT),
			hhmm_to_colon(dep_time),
			arr_date.strftime(DATE_FMT),
			hhmm_to_colon(arr_time),
			get_cabin_class(airline, bkg_class),
			"non stop",
			"",
			airline))
	return build_schedule_df(schedule)

# ---------------------------------------------------------------------------
# Amadeus - FXD fare display
# ---------------------------------------------------------------------------
# e.g.  "1   EK 415  Q  19FEB  SYD 1 DXB 3  0600  1320   E0/388          30"
#       "    EK   3  Q  19FEB  DXB 3 LHR 3  1430  1820   E0/388  2320    30"
#       "2   EK  74  L  21FEB  CDG2C DXB 3  1425  0015+1 E0/388          30"  (2C = terminal)
#       "1QF AY5024  N  19FEB  SYD 1 BKK    1025  1610   ..."                 (QF = operating carrier)
#       " CX AY5091  Q  22FEB  HKG 1 SYD 1  2120  0935+1 ..."
_AL = r'(?:[A-Z][A-Z0-9]|[0-9][A-Z])'      # IATA airline code always contains a letter
AMADEUS_FXD_PATTERN = re.compile(
	r'^\s*\d?'                              # journey number (first segment of each journey only)
	rf'(?:({_AL})\s*(?={_AL}\s*\d{{1,4}}\s+[A-Z]\s+\d{{2}}[A-Z]{{3}}))?\s*'   # optional operating carrier
	rf'({_AL})\s*(\d{{1,4}})\s+'            # marketing airline, flight number
	r'([A-Z])\s+'                           # booking class
	r'(\d{2}[A-Z]{3})\s+'                   # departure date
	r'([A-Z]{3})(?:\d[A-Z])?\s+(?:\d\s+)?'  # origin (+ terminal, attached or separate)
	r'([A-Z]{3})(?:\s+\d)?\s+'              # destination (+ terminal)
	r'(\d{4})\s+(\d{4})(?:\+(\d))?'         # dep time, arr time, +N days
)

def format_amadeus_fxd(text):
	text = clean_pasted_text(text)
	# FXD returns many recommendations; each is a separate itinerary option.
	blocks = re.split(r'-+\s*RECOMMENDATION\s+\d+\s+OF\s+\d+[^\n]*', text)
	matched_blocks = []
	for block in blocks:
		block_rows = [m.groups() for m in map(AMADEUS_FXD_PATTERN.match, block.split('\n')) if m]
		if block_rows:
			matched_blocks.append(block_rows)
	if not matched_blocks:
		return build_schedule_df([])

	rows = matched_blocks[0]
	dep_dates = resolve_ddmmm_dates([r[4] for r in rows])
	schedule = []
	for (operating, airline, number, bkg_class, _, origin, dest, dep_time, arr_time, plus_days), dep_date in zip(rows, dep_dates):
		arr_date = dep_date + timedelta(days=int(plus_days or 0))
		schedule.append((
			f"{airline}{number}",
			bkg_class,
			origin,
			dest,
			dep_date.strftime(DATE_FMT),
			hhmm_to_colon(dep_time),
			arr_date.strftime(DATE_FMT),
			hhmm_to_colon(arr_time),
			get_cabin_class(airline, bkg_class),
			"non stop",
			"",
			operating or airline))
	df = build_schedule_df(schedule)
	if len(matched_blocks) > 1:
		df.attrs['note'] = (f"{len(matched_blocks)} fare recommendations were pasted. Only the first one was formatted - "
			"paste a single recommendation to format a different option.")
	return df

# ---------------------------------------------------------------------------
# Gold Medal - itinerary page ("Your Selected Flight Details")
# ---------------------------------------------------------------------------
GOLDMEDAL_ITINERARY_PATTERN = re.compile(
	r'^[ \t]*([A-Za-z ]+?)[ \t]*\(([A-Z])\)[ \t]*\n'                              # Economy (L)
	r'[ \t]*([A-Z0-9]{2}\d{1,4})[ \t]*\n'                                         # AI162
	r'[^\n]*\n'                                                                   # marketing airline name
	r'(?:[ \t]*Operated by ([^\n]+?)[ \t]*\n)?'                                   # optional operating airline
	r'[^\n]*\(([A-Z]{3})\)[ \t]*\n'                                               # origin
	r'[ \t]*(\d{2}:\d{2})[ \t]*/[ \t]*(\d{2}-[A-Za-z]{3}-\d{4})[ \t]*\n'          # dep time / date
	r'.*?\(([A-Z]{3})\)[ \t]*\n'                                                  # destination (terminal, duration, baggage skipped)
	r'[ \t]*(\d{2}:\d{2})[ \t]*/[ \t]*(\d{2}-[A-Za-z]{3}-\d{4})',                 # arr time / date
	re.M | re.S)

def _normalise_dmy(date_str, fmt):
	return datetime.strptime(date_str.title(), fmt).strftime(DATE_FMT)

def format_goldmedal_itinerary(text):
	text = clean_pasted_text(text)
	matches = list(GOLDMEDAL_ITINERARY_PATTERN.finditer(text))
	schedule, stopovers = [], []
	for i, m in enumerate(matches):
		cabin, bkg_class, flight_no, operator, origin, dep_time, dep_date, dest, arr_time, arr_date = m.groups()
		schedule.append((
			flight_no,
			bkg_class,
			origin,
			dest,
			_normalise_dmy(dep_date, DATE_FMT),
			dep_time,
			_normalise_dmy(arr_date, DATE_FMT),
			arr_time,
			cabin.strip(),
			"non stop",
			"",
			operator or flight_no[:2]))
		# "Stopover at Delhi, India (DEL)1h 10m" sits between this segment and the next
		gap_end = matches[i + 1].start() if i + 1 < len(matches) else m.end()
		stop = re.search(r'Stopover[^\n]*?\)\s*(\d+h\s*\d+m)', text[m.end():gap_end])
		stopovers.append(stop.group(1) if stop else '')
	return build_schedule_df(schedule, stopovers)

# ---------------------------------------------------------------------------
# Gold Medal - quote screen
# ---------------------------------------------------------------------------
GOLDMEDAL_QUOTE_PATTERN = re.compile(
	r'^(?:[ \t]*Operated by ([^\n]+?)[ \t]*\n)?'                                  # optional operating airline
	r'[ \t]*([A-Za-z ]+?)[ \t]*\(([A-Z])\)[ \t]*\n'                               # Economy (Q)
	r'[^\n]*\n'                                                                   # baggage (1PC)
	r'[ \t]*(\d{2} [A-Za-z]{3} \d{2})[ \t]*\n'                                    # 05 APR 27
	r'[ \t]*([A-Z]{3})(\d{2}:\d{2})[ \t]*\n'                                      # LCY13:10
	r'.*?^[ \t]*Flight ([A-Z0-9]{2}\d{1,4})[ \t]*\n'                              # city, terminal, duration skipped
	r'[ \t]*(\d{2} [A-Za-z]{3} \d{2})[ \t]*\n'                                    # arrival date
	r'[ \t]*([A-Z]{3})(\d{2}:\d{2})',                                             # ZRH15:50
	re.M | re.S)

def format_goldmedal_quote(text):
	text = clean_pasted_text(text)
	matches = list(GOLDMEDAL_QUOTE_PATTERN.finditer(text))
	schedule, stopovers = [], []
	for i, m in enumerate(matches):
		operator, cabin, bkg_class, dep_date, origin, dep_time, flight_no, arr_date, dest, arr_time = m.groups()
		schedule.append((
			flight_no,
			bkg_class,
			origin,
			dest,
			_normalise_dmy(dep_date, '%d %b %y'),
			dep_time,
			_normalise_dmy(arr_date, '%d %b %y'),
			arr_time,
			cabin.strip(),
			"non stop",
			"",
			operator or flight_no[:2]))
		# "Stopover at Zurich, Switzerland (ZRH) for 2h 5m" sits between this segment and the next
		gap_end = matches[i + 1].start() if i + 1 < len(matches) else m.end()
		stop = re.search(r'Stopover[^\n]*?\bfor\s+(\d+h\s*\d+m)', text[m.end():gap_end])
		stopovers.append(stop.group(1) if stop else '')
	return build_schedule_df(schedule, stopovers)

# ---------------------------------------------------------------------------
# Right Rez
# ---------------------------------------------------------------------------
# e.g.  "$1352.49 ... "
#       "Delta 8738 (V)  Economy - Seats Remaining: 9+"
#       "Operated By: Air France"
#       "Sunday, June 6, 2027"                          <- departure date
#       "New York (JFK)"
#       "Depart: 1:00 AM         Sunday, June 6, 2027"  <- arrival date (sits beside the departure time)
#       "Paris (CDG)"
#       "Arrive: 2:10 PM   Travel Time: 7h 10m"         (overnight: "Arrive: 10:05 AM (+1 day)")
RIGHTREZ_PRICE_PATTERN = re.compile(r'\$\s*([\d,]+(?:\.\d{1,2})?)')
RIGHTREZ_SEGMENT_PATTERN = re.compile(
	r'^[ \t]*([A-Za-z][A-Za-z .&\'-]*?)[ \t]+(\d{1,4})[ \t]*\(([A-Z])\)((?:,[ \t]*\d{1,4}[ \t]*\([A-Z]\))*)[ \t]+([A-Za-z ]+?)(?:[ \t]*-[ \t]*Seats Remaining[^\n]*)?[ \t]*\n'  # Delta 8738 (V)  Economy - Seats Remaining (seats part sometimes absent; connecting cards add ", 900 (A)")
	r'(?:[ \t]*Operated By:[ \t]*([^\n]*?)[ \t]*\n)?'                                          # optional operating airline
	r'[ \t]*[A-Za-z]+,[ \t]*([A-Za-z]+ \d{1,2}, \d{4})[ \t]*\n'                                # Sunday, June 6, 2027 (departure date)
	r'[^\n]*\(([A-Z]{3})\)[ \t]*\n'                                                            # New York (JFK)
	r'[ \t]*Depart:[ \t]*(\d{1,2}:\d{2}[ \t]*[AP]M)[ \t]+(?:Nonstop[ \t]+|([^\n]*?\([A-Z]{3}\)[^\n]*?)[ \t]+)?(?:[A-Za-z]+,[ \t]*)?([A-Za-z]+ \d{1,2}, \d{4})[ \t]*\n'  # dep time + connection city/layover (connecting cards) + arrival date
	r'[^\n]*\(([A-Z]{3})\)[ \t]*\n'                                                            # Paris (CDG)
	r'[ \t]*Arrive:[ \t]*(\d{1,2}:\d{2}[ \t]*[AP]M)([^\n]*)',                                  # arr time + rest of line
	re.MULTILINE)

def airline_name_to_code(name):
	"""'Delta' / 'Air France' -> IATA code, using airlines.json (code -> name). Returns None if unknown."""
	key = re.sub(r'\s+', ' ', name).strip().lower()
	if not key:
		return None
	names = {code: str(full).strip().lower() for code, full in airlines.items()}
	for code, full in names.items():
		if full == key:
			return code
	starts = [code for code, full in names.items() if full.startswith(key + ' ')]
	if starts:
		return min(starts, key=lambda c: len(names[c]))
	return None

def parse_money(text):
	"""'$1,352.49' / '1352.5' -> Decimal, or None when blank or not a valid amount."""
	cleaned = re.sub(r'[\s$,]', '', str(text or ''))
	if not re.fullmatch(r'\d+(?:\.\d{1,2})?', cleaned):
		return None
	return Decimal(cleaned)

# Warning-circle icon (inline SVG, Phosphor-style bold stroke) shown before the land price callout
WARNING_ICON_SVG = (
	'<svg class="price-note-icon" viewBox="0 0 256 256" aria-hidden="true">'
	'<circle cx="128" cy="128" r="104" fill="none" stroke="currentColor" stroke-width="20"/>'
	'<line x1="128" y1="72" x2="128" y2="136" stroke="currentColor" stroke-width="20" stroke-linecap="round"/>'
	'<circle cx="128" cy="176" r="12" fill="currentColor"/></svg>')

def bundled_price_html(air_price, land_price, bundled_price, compact=False):
	"""Air + Land = Bundled card (with the land price callout). Used for the live result and for history."""
	return (
		f'<div class="price-summary{" compact" if compact else ""}">'
		'<div class="price-calc">'
		f'<div class="price-cell"><span class="price-cap">Air</span><span class="price-val">${air_price:,.2f}</span></div>'
		'<div class="price-op">+</div>'
		f'<div class="price-cell"><span class="price-cap">Land</span><span class="price-val">${land_price:,.2f}</span></div>'
		'<div class="price-op">=</div>'
		f'<div class="price-cell price-total"><span class="price-cap">Bundled price, per person</span><span class="price-val">${bundled_price:,.2f}</span></div>'
		'</div>'
		'<div class="price-note">' + WARNING_ICON_SVG +
		'<span><strong>Land price represents what USER Inputted.</strong> Confirm it matches the per person rate shown in the reservation system.</span></div>'
		'</div>')

def _rightrez_clean(text):
	"""Normalise a Right Rez paste: any line break -> newline, odd/zero-width whitespace -> plain space, no blank lines."""
	text = re.sub(r'\r\n?|[\u2028\u2029\x0b\x0c\x85]', '\n', text or '')
	text = re.sub(r'[\u200b\u200c\u200d\u2060\ufeff\u00ad]', '', text)
	text = re.sub(r'[^\S\n]+', ' ', text)
	lines = (line.strip() for line in text.split('\n'))
	return '\n'.join(line for line in lines if line) + '\n'

def extract_rightrez_price(text):
	"""The per-person air price at the top of a Right Rez paste (first $ amount), or None."""
	text = _rightrez_clean(text)
	first_segment = RIGHTREZ_SEGMENT_PATTERN.search(text)
	head = text[:first_segment.start()] if first_segment else text
	m = RIGHTREZ_PRICE_PATTERN.search(head)
	return parse_money(m.group(1)) if m else None

def _rightrez_clock(time_str):
	return datetime.strptime(re.sub(r'\s+', '', time_str).upper(), '%I:%M%p')

def _rightrez_date(date_str):
	for fmt in ('%B %d, %Y', '%b %d, %Y'):
		try:
			return datetime.strptime(date_str, fmt)
		except ValueError:
			pass
	raise ValueError(f"Could not read the date '{date_str}'")

def format_rightrez(text):
	text = _rightrez_clean(text)
	schedule = []
	hidden_connections = []
	for m in RIGHTREZ_SEGMENT_PATTERN.finditer(text):
		airline_name, number, bkg_class, extra_flights, cabin, operator, dep_date, origin, dep_time, connection, arr_date, dest, arr_time, tail = m.groups()
		code = airline_name_to_code(airline_name)
		if not code:
			raise ValueError(f"Airline '{airline_name.strip()}' was not recognised. Add it to airlines.json.")
		# A connecting card lists several flights on one header ("306 (A), 900 (A)") and one operator per flight.
		extra_numbers_and_classes = re.findall(r'(\d{1,4})[ \t]*\(([A-Z])\)', extra_flights)
		flight_numbers = '/'.join([number] + [extra_number for extra_number, _ in extra_numbers_and_classes])
		bkg_classes = '/'.join([bkg_class] + [extra_class for _, extra_class in extra_numbers_and_classes])
		operators = list(dict.fromkeys(name.strip() for name in (operator or '').split(',') if name.strip()))
		operating_codes = [airline_name_to_code(name) or name for name in operators] or [code]
		operating_code = operating_codes[0] if len(operating_codes) == 1 else ' / '.join(airlines.get(op, op) for op in operating_codes)

		if extra_numbers_and_classes or connection:
			hidden_connections.append(f"{code}{flight_numbers} ({origin} to {dest})")

		dep_dt = _rightrez_date(dep_date).replace(hour=_rightrez_clock(dep_time).hour, minute=_rightrez_clock(dep_time).minute)
		arr_clock = _rightrez_clock(arr_time)
		arr_day = _rightrez_date(arr_date)
		days_later = re.search(r'\(\+(\d+) days?\)', tail)
		if days_later and (arr_day - dep_dt.replace(hour=0, minute=0)).days != int(days_later.group(1)):
			raise ValueError(
				f"{code}{flight_numbers}: the dates ({dep_date} to {arr_date}) don't match the '(+{days_later.group(1)} day)' marker. Check the pasted text.")

		schedule.append((
			f"{code}{flight_numbers}",
			bkg_classes,
			origin,
			dest,
			dep_dt.strftime(DATE_FMT),
			dep_dt.strftime('%H:%M'),
			arr_day.strftime(DATE_FMT),
			arr_clock.strftime('%H:%M'),
			cabin.strip(),
			connection.strip() if connection else "non stop",
			"",
			operating_code))
	df = build_schedule_df(schedule)
	df.attrs['air_price'] = extract_rightrez_price(text)
	if hidden_connections:
		df.attrs['warning'] = (
			f"**Hidden connection:** {', '.join(hidden_connections)}. "
			"The connection is not broken out in the table, so the times cover the whole trip. "
			"In Right Rez, open **More Information...** on each of these flights, then paste the full schedule and format again.")
	return df

COPY_BUTTON_HEIGHT = 48
COPY_STATUS_SECONDS = 2.5

# Runs in its own iframe because Streamlit strips <script> from st.markdown. Copies the schedule as an HTML table
# (pastes as a real table into email/Word) plus tab-separated text (pastes into Excel/plain editors).
COPY_BUTTON_PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
	body { margin: 0; padding: 6px 0; font-family: Arial, Helvetica, sans-serif; background: transparent; }
	button { background: #1F6C9F; color: #FFFFFF; border: 1px solid #1F6C9F; border-radius: 6px; padding: 0.5em 1.1em;
		font-size: 14px; font-weight: 500; cursor: pointer; transition: background 150ms ease, transform 150ms ease; }
	button:hover { background: #185A85; border-color: #185A85; }
	button:active { transform: scale(0.98); }
	button:focus-visible { outline: 2px solid #1F6C9F; outline-offset: 2px; }
	#status { margin-left: 12px; font-size: 13px; color: #346538; }
	#status.failed { color: #9F2F2D; }
</style></head><body>
<button id="copy" type="button">Copy schedule</button><span id="status" role="status"></span>
<script>
const SCHEDULE = __PAYLOAD__;
const STATUS_SECONDS = __STATUS_SECONDS__;
const CELL_STYLE = 'border:1px solid #333333;padding:6px 7px;text-align:left;vertical-align:top;font-family:Arial,Helvetica,sans-serif;font-size:13px;color:#111111;background:#FFFFFF;';

function buildTable() {
	const table = document.createElement('table');
	table.style.cssText = 'border-collapse:collapse;border:1px solid #333333;';
	const addRow = (values, tag) => {
		const row = table.insertRow();
		values.forEach(value => {
			const cell = document.createElement(tag);
			cell.style.cssText = CELL_STYLE + (tag === 'th' ? 'font-weight:700;' : '');
			cell.textContent = value;
			row.appendChild(cell);
		});
	};
	addRow(SCHEDULE.columns, 'th');
	SCHEDULE.rows.forEach(values => addRow(values, 'td'));
	return table;
}

function plainText() {
	return [SCHEDULE.columns].concat(SCHEDULE.rows).map(row => row.join('\\t')).join('\\n');
}

async function copyWithClipboardApi(table) {
	await navigator.clipboard.write([new ClipboardItem({
		'text/html': new Blob([table.outerHTML], {type: 'text/html'}),
		'text/plain': new Blob([plainText()], {type: 'text/plain'}),
	})]);
}

function copyBySelection(table) {
	const holder = document.createElement('div');
	holder.style.cssText = 'position:fixed;left:-9999px;top:0;';
	holder.appendChild(table);
	document.body.appendChild(holder);
	const range = document.createRange();
	range.selectNode(table);
	const selection = window.getSelection();
	selection.removeAllRanges();
	selection.addRange(range);
	const copied = document.execCommand('copy');
	selection.removeAllRanges();
	holder.remove();
	if (!copied) throw new Error('the browser refused the copy command');
}

function showStatus(message, failed) {
	const status = document.getElementById('status');
	status.textContent = message;
	status.className = failed ? 'failed' : '';
	clearTimeout(showStatus.timer);
	showStatus.timer = setTimeout(() => { status.textContent = ''; }, STATUS_SECONDS * 1000);
}

document.getElementById('copy').addEventListener('click', async () => {
	const table = buildTable();
	try {
		try {
			await copyWithClipboardApi(table);
		} catch (apiError) {
			copyBySelection(table);
		}
		showStatus('Copied to clipboard', false);
	} catch (error) {
		showStatus('Could not copy: ' + error.message, true);
	}
});
</script></body></html>"""

def render_copy_schedule_button(schedule_df):
	"""Button under the schedule table that copies the table (not the script) to the clipboard."""
	payload = json.dumps({
		'columns': [str(column) for column in schedule_df.columns],
		'rows': schedule_df.astype(str).values.tolist()}).replace('</', '<\\/')
	page = COPY_BUTTON_PAGE.replace('__PAYLOAD__', payload).replace('__STATUS_SECONDS__', str(COPY_STATUS_SECONDS))
	# components.v1.html is deprecated in favour of st.iframe; fall back for older hosted Streamlit versions.
	if hasattr(st, 'iframe'):
		st.iframe(page, height=COPY_BUTTON_HEIGHT)
	else:
		components.html(page, height=COPY_BUTTON_HEIGHT)

def generate_script(df):
	script = ""
	previous_segment_date = None
	for i, row in df.iterrows():
		departure_city = airport_codes.get(row['From'], row['From']) 
		arrival_city = airport_codes.get(row['To'], row['To']) 
		depart_time = row['Dep Time']
		arrive_time = row['Arr Time']
		airline = airlines.get(row["Airline"], row["Airline"])
		operating_airlines = row.get(row['Operating Airlines'], row['Operating Airlines']).strip()
		
		dep_time = datetime.strptime(depart_time, "%H:%M").strftime("%I:%M %p")
		arr_time = datetime.strptime(arrive_time, "%H:%M").strftime("%I:%M %p")
		
		current_segment_date = pd.to_datetime(row['Arr Date'])
		
		# For the first row, skip the logic until previous_segment_date is set
		if i==0:  #we know this is the first segment
			script_open = f"We're able to offer:\n\n"
		elif i == df.index[-1]:
			script_open = f'Our final leg would be '
		elif abs((current_segment_date - previous_segment_date).days) > 5:
			script_open = f'On the return we have'
		elif abs((current_segment_date - previous_segment_date).days) <= 2 :
			script_open = f'This flight would connect to'
		else:
			script_open = f'Next we have'
			
		# Update previous_segment_date after the check
		previous_segment_date = current_segment_date
		
		# Append the script_open to the overall script
		script += (script_open + f" **{airline}** flight **{row['Flight Number']}** departing from **{departure_city}** on **{row['Dep Date']}** at **{dep_time}** and arriving into **{arrival_city}** on **{row['Arr Date']}** at **{arr_time}**. This flight is operated by *{operating_airlines}*. \n\n")
		
	return script

st.set_page_config(layout='wide', page_title='Air Schedule Tool', page_icon=":material/flight:")

inject_theme()

display_price = 0
long_text = None

if 'format' not in st.session_state:
	st.session_state.format = False
	
if 'history' not in st.session_state:
	st.session_state.history = []
	
if 'text' not in st.session_state:
	st.session_state.text = ""
	
if 'price' not in st.session_state:
	st.session_state.price = ""
	
if 'widget' not in st.session_state:
	st.session_state.widget = ""

def clear_text():
	st.session_state.text = ""
	st.session_state.price = st.session_state.widget
	st.session_state.widget = ""
	st.session_state.land_price = ""
	st.session_state.air_price_manual = ""

def request_format():
	# Pressing Enter in a price box acts like pressing Format flight schedule (otherwise the result disappears on rerun).
	st.session_state['format_requested'] = True


DISCLAIMER_TEXT = "Airfare is subject to rate change and availability until your reservation is confirmed with air deposit."

# What to paste, shown as the placeholder in the paste box
SOURCE_PASTE_HINTS = {
	'Tropics': 'Paste the flight lines copied from the Tropics UI',
	'Air Department': 'Paste the schedule from the Air Department email',
	'AMADEUS': 'Paste the Amadeus flight lines',
	'AMADEUS - UNCONFIRMED': 'Paste the unconfirmed Amadeus flight lines',
	'AMADEUS - HELD FLIGHTS (RTIM)': 'Paste the held flights (RTIM) lines',
	'AMADEUS - FXD FARE DISPLAY': 'Paste the fare display (FXD) output',
	'GOLD MEDAL - ITINERARY PAGE': 'Paste the Gold Medal itinerary page',
	'GOLD MEDAL - QUOTE SCREEN': 'Paste the Gold Medal quote screen',
	'Right Rez': 'Paste the full flight card, including the price at the top',
}

def parse_schedule(source, text, get_flag=False):
	"""Run the parser that matches the selected source. Parsers themselves are unchanged."""
	parsers = {
		'Tropics': format_tropics_flights,
		'Air Department': format_airdept_flights,
		'AMADEUS': lambda t: format_amadeus(t, get_flag=get_flag),
		'AMADEUS - UNCONFIRMED': format_amadeus_unconfirmed,
		'AMADEUS - HELD FLIGHTS (RTIM)': format_amadeus_rtim,
		'AMADEUS - FXD FARE DISPLAY': format_amadeus_fxd,
		'GOLD MEDAL - ITINERARY PAGE': format_goldmedal_itinerary,
		'GOLD MEDAL - QUOTE SCREEN': format_goldmedal_quote,
		'Right Rez': format_rightrez,
	}
	return parsers[source](text)

def source_label(source):
	return SOURCE_VARIANT_LABELS.get(source, source)

def run_head_html(label, timestamp, run_no=None):
	"""Small header strip: [Run n] [source chip] time."""
	run = f'<span class="run-no">Run {run_no}</span>' if run_no else ''
	return (f'<div class="run-head">{run}<span class="chip">{label}</span>'
		f'<span class="run-time">{timestamp.strftime("%b %d, %I:%M %p")}</span></div>')

# Why an agent would pick each source; mirrors SOURCE_GROUPS and the second picker for Amadeus and AUS/NZ.
SOURCE_CHOICE_GUIDE = (
    ("Tropics", "The schedule was copied from the Tropics UI.", ()),
    (
        LONGITUDE_GROUP,
        (
            "The schedule is a Right Rez flight card (Uniworld related). Paste the whole card, price included, "
            "and add a land price to see the bundled air + land price."
        ),
        (),
    ),
    ("Air Department", "An Air Department agent emailed you the schedule.", ()),
    (
        "Amadeus",
        (
            "You are copying straight from Amadeus. <strong>Only Air Department agents should select this.</strong> "
            "If you are a reservation agent, you likely want to use the Air Department source.<br>Once Amadeus is slelected, be sure to pick the correct screen you copied from:"
        ),
        (
            ("Amadeus", "standard flight lines."),
            (
                "Amadeus - Unconfirmed",
                "flight lines for flights that are not yet confirmed.",
            ),
            (
                "Amadeus - Held flights (RTIM)",
                "the held or sold flights shown by the RTIM command.",
            ),
            (
                "Amadeus - Fare display (FXD)",
                "the fare display output. If it lists several recommendations, paste one to format that option.",
            ),
        ),
    ),
    (
        "AUS/NZ",
        "The schedule comes from Gold Medal (Australia and New Zealand). Then pick the page you copied from:",
        (
            (
                "Gold Medal - Itinerary page",
                "the &ldquo;Your Selected Flight Details&rdquo; itinerary page.",
            ),
            ("Gold Medal - Quote screen", "the quote screen."),
        ),
    ),
)

def _source_choice_guide_html():
	items = []
	for name, why, variants in SOURCE_CHOICE_GUIDE:
		variant_html = ''.join(f'<li><strong>{variant}</strong>: {variant_why}</li>' for variant, variant_why in variants)
		items.append(f'<li><strong>{name}</strong>: {why}' + (f'<ul>{variant_html}</ul>' if variant_html else '') + '</li>')
	return '<ul class="source-guide">' + ''.join(items) + '</ul>'

PRICE_CAPTURE_GUIDE_HTML = (
	'<div class="empty-section"><div class="empty-section-title">Optional: capture a price</div>'
	'<p>Turn on <strong>Capture price</strong> in step 3 and enter the per person price <em>before</em> you format. The price is not added to the table or the script. It is saved with the schedule so you '
	'can see it in <strong>Show previous requests</strong>.</p></div>')

BUNDLING_GUIDE_HTML = (
	f'<div class="empty-section"><div class="empty-section-title">{LONGITUDE_GROUP}: bundled price</div>'
	'<p>The air price is read from the top of the pasted flight card. If it is missing, enter it under <strong>Pricing</strong>. '
	'Then enter the per person <strong>Land price</strong> to see Air + Land = Bundled price, per person. The land price is exactly what you '
	'typed, so confirm it matches the per person rate in the reservation system.</p></div>')

HISTORY_GUIDE_HTML = (
	'<div class="empty-section"><div class="empty-section-title">Show previous requests</div>'
	'<p>The checkbox at the bottom of the page lists every schedule you have formatted in this session, with its table, script and price, '
	'so you can look back at an earlier quote without pasting it again. The list clears when you refresh or close the page.</p></div>')

def empty_state_html(source_group):
	"""The instruction box shown before a schedule is formatted. Longitude/RightRez gets the bundled price notes instead of the optional price capture notes."""
	return (
		'<div class="empty-state">'
		'<div class="empty-title">Your formatted schedule will appear here</div>'
		'<ol><li>Choose where the schedule came from. Pick the button that matches the system you copied it from, '
		'because each system is read in its own way:'
		+ _source_choice_guide_html() +
		'<span class="source-warning">If you pick the wrong one, you will see an error or no flights, so switch and try again.</span></li>'
		"<li>Paste the schedule you'd like turned into a clean table into the box</li>"
		'<li>Select <strong>Format flight schedule</strong></li></ol>'
		+ (BUNDLING_GUIDE_HTML if source_group == LONGITUDE_GROUP else PRICE_CAPTURE_GUIDE_HTML)
		+ HISTORY_GUIDE_HTML
		+ '</div>')

tab_air, tab_email = st.tabs(["Flight Schedules", "HTML Emails"])

# Rendered first so an st.stop() in the flight flow below can never cut this tab off.
with tab_email:
	render_email_formatter()

with tab_air:
	st.title("Formatting Tool")
	st.markdown('<p class="page-sub">Turn a pasted air schedule into a customer-ready table and DOT script.</p>', unsafe_allow_html=True)

	col1, col2, col3 = st.columns([0.34, 0.05, 0.561])

	with col1:
		st.markdown('<div class="step-label"><span class="step-no">1</span>Where did you get the schedule?</div>', unsafe_allow_html=True)
		group_names = list(SOURCE_GROUPS)
		st.session_state.setdefault('source_group', group_names[0])
		st.session_state.setdefault('last_source_group', st.session_state['source_group'])

		def _keep_source_selected():
			# Clicking the selected button would un-select it; put the previous choice back so one is always selected.
			if st.session_state.get('source_group') is None:
				st.session_state['source_group'] = st.session_state['last_source_group']
			st.session_state['last_source_group'] = st.session_state['source_group']

		if hasattr(st, 'segmented_control'):
			source_group = st.segmented_control('Schedule system', group_names, key='source_group', on_change=_keep_source_selected,
				label_visibility='collapsed', help="Selection dictates how the schedule gets parsed")
		else:
			source_group = st.radio('Schedule system', group_names, key='source_group', horizontal=True, on_change=_keep_source_selected,
				label_visibility='collapsed', help="Selection dictates how the schedule gets parsed")
		source_group = source_group or st.session_state['last_source_group']
		st.session_state['last_source_group'] = source_group
		variants = SOURCE_GROUPS[source_group]
		st.markdown(source_help_html(source_group), unsafe_allow_html=True)
		if len(variants) > 1:
			sked_source = st.selectbox('Which screen or format?', variants, key='source_variant',
				format_func=lambda v: SOURCE_VARIANT_LABELS.get(v, v))
		else:
			sked_source = variants[0]

		st.markdown('<div class="step-label"><span class="step-no">2</span>Paste the schedule</div>', unsafe_allow_html=True)
		data = st.text_area(label='inputted schedule', label_visibility='collapsed', height=250, value=st.session_state.text,
			placeholder=SOURCE_PASTE_HINTS.get(sked_source, 'Paste the schedule here'))
		st.session_state.text = data

		price = False
		air_price = land_price = bundled_price = None
		if sked_source == 'Right Rez':
			# Right Rez pastes carry the air price; the agent adds the land price to get a bundled price.
			st.session_state.setdefault('land_price', '')
			st.session_state.setdefault('air_price_manual', '')
			st.markdown('<div class="step-label"><span class="step-no">3</span>Pricing<span class="step-note">per person</span></div>', unsafe_allow_html=True)
			air_price = extract_rightrez_price(data)
			# The slot keeps the same height before and after the paste, so the Format button never moves when the
			# price is detected (a moving button makes the first click miss).
			if air_price is not None:
				st.markdown(f'<div class="pricing-slot"><div class="pricing-row"><span>Air price (from paste)</span><span class="pricing-num">${air_price:,.2f}</span></div></div>', unsafe_allow_html=True)
			elif not data.strip():
				st.markdown('<div class="pricing-slot"><div class="pricing-row"><span>Air price</span><span class="pricing-pending">Read from the paste</span></div></div>', unsafe_allow_html=True)
			else:
				manual_air = st.text_input('Air price', key='air_price_manual', placeholder='1,352.49', on_change=request_format,
					help="No price was found at the top of the pasted text. Enter the air price here.")
				air_price = parse_money(manual_air)
				if manual_air and air_price is None:
					st.warning("Enter the air price as a number, for example 1352.49.")
			land_input = st.text_input('Land price', key='land_price', placeholder='2,500.00', on_change=request_format,
				help="Enter the land price per person to see the bundled air + land price.")
			land_price = parse_money(land_input)
			if land_input and land_price is None:
				st.warning("Enter the land price as a number, for example 2500.00.")
			if air_price is not None and land_price is not None:
				bundled_price = air_price + land_price
				price = bundled_price
		else:
			st.markdown('<div class="step-label"><span class="step-no">3</span>Pricing<span class="step-note">optional</span></div>', unsafe_allow_html=True)
			recordPrice = st.toggle('Capture price',
				help='Used only to show the price at the time of formatting when looking through previous requests. Enter the price before formatting, otherwise it will not be captured.')
			if recordPrice:
				price_inputted = st.text_input('Schedule price - per person', key='widget', placeholder='1,352.49', on_change=request_format)
				if price_inputted:
					if parse_money(price_inputted) is None:
						st.warning("Please enter a valid price, for example 1352.49.")
					else:
						price = parse_money(price_inputted)

		btn_format, btn_clear = st.columns([0.5, 0.5])
		with btn_format:
			format = st.button("Format flight schedule", key='format_btn')
		with btn_clear:
			st.button('Clear', key='clear_button', on_click=clear_text)

	format_requested = bool(format) or st.session_state.pop('format_requested', False)
	if format_requested and data:
		timestamp = datetime.now()
		st.session_state.format = True
		with col3:
			try:
				with st.spinner("Formatting..."):
					schedule = parse_schedule(sked_source, data)
			except Exception as e:
				st.warning("We couldn't read that schedule. Check that the source selected on the left matches what you pasted, then try again.")
				with st.expander("Details"):
					st.write(str(e))
				st.stop()

		if st.session_state.format and isinstance(schedule, pd.DataFrame):
			with col3:
				if schedule.attrs.get('note'):
					st.info(schedule.attrs['note'])
				if schedule.attrs.get('warning'):
					st.warning(schedule.attrs['warning'])
				try:
					st.markdown(run_head_html(source_label(sked_source), timestamp), unsafe_allow_html=True)
					st.markdown("### DOT SCRIPT", help = 'Only major airports are currently mapped. Some DOT scripts will return the Airport code, especially if lesser used airports are included in the schedule')
					script = generate_script(schedule)
					st.markdown(script)

					st.markdown(f'<p class="disclaimer">{DISCLAIMER_TEXT}</p>', unsafe_allow_html=True)

					tropics_column_order = [
					'Flight No',
					'From',
					'To',
					'Dep Date',
					'Dep Time',
					'Arr Date',
					'Arr Time',
					'Cabin Class',
					'Layover Time',
					'Operating Airlines']

					airdept_column_order = [
					'Flight No',
					'From',
					'To',
					'Dep Date',
					'Dep Time',
					'Arr Date',
					'Arr Time',
					'Cabin Class',
					'Operating Airlines']

					formatted_df = schedule[airdept_column_order] if sked_source == "Air Department" else schedule[tropics_column_order]
					# Gridlines come from the .sched-table rule in theme.py (1px borders so the table pastes cleanly)
					html_table = formatted_df.to_html(classes='sched-table', index=False, border=1)
					st.markdown(f'<div class="sched-wrap">{html_table}</div>', unsafe_allow_html=True)
					render_copy_schedule_button(formatted_df)

					if sked_source == 'Right Rez':
						if bundled_price is not None:
							st.markdown(bundled_price_html(air_price, land_price, bundled_price), unsafe_allow_html=True)
						elif air_price is None:
							st.info("No air price was found in the pasted text. Enter it under Pricing to see the bundled price.")
						else:
							st.info("Enter a land price under Pricing to see the bundled air and land price.")

					st.session_state.history.append({
						"timestamp": timestamp,
						"schedule": formatted_df,
						"script": script,
						"price": float(price) if price else '',
						"source": sked_source,
						"air_price": air_price,
						"land_price": land_price,
						"bundled_price": bundled_price
						})

				except Exception as e:
					st.error(f"There was an error with formatting the provided schedule or generating the DOT Script. Please review the schedule inputted to ensure its copied/pasted correctly and the correct schedule source is selected. \n\nErrorMessage: {e}")
					st.markdown("Based on what was provided, the current output for the schedule is:")
					st.dataframe(schedule)
	else:
		with col3:
			if format and not data:
				st.info("Paste a schedule in step 2, then select Format flight schedule.")
			else:
				st.markdown(empty_state_html(source_group), unsafe_allow_html=True)

	# Toggle to show/hide history
	st.divider()
	history_count = len(st.session_state.history)
	show_history = st.checkbox(f"Show previous requests ({history_count})", key='show_history')

	if show_history and st.session_state.history:
		st.subheader("Past schedules")
		for idx, entry in enumerate(reversed(st.session_state.history), 1):
			run_no = history_count - idx + 1
			with st.container(border=True):
				st.markdown(run_head_html(source_label(entry.get('source', '')), entry['timestamp'], run_no), unsafe_allow_html=True)
				if entry.get('source') != 'Right Rez':
					if isinstance(entry['price'], float):
						formatted_price = f"Price Inputted at Time of Formatting: **${entry['price']:,.2f}**"
					else:
						formatted_price = 'No price inputted at time of formatting'
					st.markdown(formatted_price)
				st.markdown('<div class="mini-label">Formatted schedule</div>', unsafe_allow_html=True)
				historic_df = pd.DataFrame(entry['schedule'])
				st.markdown(f'<div class="sched-wrap">{historic_df.to_html(classes="sched-table", index=False, border=1)}</div>', unsafe_allow_html=True)
				if entry.get('source') == 'Right Rez':
					# Right Rez runs show the Air + Land = Bundled calculation between the schedule and the script.
					if entry.get('bundled_price') is not None:
						st.markdown(bundled_price_html(entry['air_price'], entry['land_price'], entry['bundled_price'], compact=True), unsafe_allow_html=True)
					elif entry.get('air_price') is not None:
						st.markdown(f"Air price: **${entry['air_price']:,.2f}**. No land price was entered, so no bundled price was calculated.")
					else:
						st.markdown('No air or land price available at time of formatting')
				previous_script = st.expander('Auto-generated script')
				previous_script.write(f"#### Script: \n\n{entry['script']}")
				previous_script.markdown(f'<p class="disclaimer">{DISCLAIMER_TEXT}</p>', unsafe_allow_html=True)
