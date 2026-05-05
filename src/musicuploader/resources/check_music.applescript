-- Probes whether the Music app is reachable and reports its iCloud Library state.
-- Returns one of: "ok", "icloud_off", or an error.
on run
    tell application "Music"
        if it is not running then launch
        try
            set libState to cloud library
            if libState is true then
                return "ok"
            else
                return "icloud_off"
            end if
        on error
            -- Older macOS versions don't expose `cloud library`; assume on.
            return "ok"
        end try
    end tell
end run
