-- Send one message through Messages.app.
-- Usage: osascript send.applescript <recipient> <text> <iMessage|SMS>
-- Recipient and text arrive as arguments, never as script source, so message
-- content can't change what this script does.
on run argv
	set recipientHandle to item 1 of argv
	set messageText to item 2 of argv
	set serviceName to item 3 of argv
	tell application "Messages"
		if serviceName is "SMS" then
			set targetAccount to first account whose service type = SMS
		else
			set targetAccount to first account whose service type = iMessage
		end if
		set targetParticipant to participant recipientHandle of targetAccount
		send messageText to targetParticipant
	end tell
	return "ok"
end run
