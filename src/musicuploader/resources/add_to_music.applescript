-- Adds a single audio file to the macOS Music app library.
-- Usage: osascript add_to_music.applescript /absolute/path/to/track.mp3
-- Returns the database ID of the newly added track on stdout.
on run argv
    if (count of argv) is 0 then
        error "no file path supplied" number 1001
    end if

    set posixPath to item 1 of argv
    set theFile to (POSIX file posixPath) as alias

    tell application "Music"
        if it is not running then launch
        set newTrack to add theFile
        return (database ID of newTrack) as string
    end tell
end run
