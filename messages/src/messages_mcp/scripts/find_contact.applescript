-- Look up people in Contacts.app whose name contains the query.
-- Usage: osascript find_contact.applescript <query> <limit>
-- Prints one line per phone number or email: name<TAB>kind<TAB>label<TAB>value
on run argv
	set query to item 1 of argv
	set maxPeople to (item 2 of argv) as integer
	set output to ""
	tell application "Contacts"
		set matches to every person whose name contains query
		set counted to 0
		repeat with p in matches
			set counted to counted + 1
			if counted > maxPeople then exit repeat
			set personName to name of p
			repeat with ph in phones of p
				set output to output & personName & tab & "phone" & tab & my labelOf(ph) & tab & (value of ph) & linefeed
			end repeat
			repeat with em in emails of p
				set output to output & personName & tab & "email" & tab & my labelOf(em) & tab & (value of em) & linefeed
			end repeat
		end repeat
	end tell
	return output
end run

on labelOf(entry)
	try
		tell application "Contacts" to set l to label of entry
		if l is missing value then return ""
		return l
	on error
		return ""
	end try
end labelOf
