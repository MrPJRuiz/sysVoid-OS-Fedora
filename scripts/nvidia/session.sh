#!/bin/sh
# Also covers sessions started independently of the login manager.
if [ -r /run/sysvoid-nouveau.env ]; then
    # Keep any independent driver filters set by the user or the session.
    sysvoid_previous_filter=${VK_LOADER_DRIVERS_DISABLE-}
    . /run/sysvoid-nouveau.env
    case ",$sysvoid_previous_filter," in
        *",$VK_LOADER_DRIVERS_DISABLE,"*) VK_LOADER_DRIVERS_DISABLE=$sysvoid_previous_filter ;;
        *) VK_LOADER_DRIVERS_DISABLE=${sysvoid_previous_filter:+$sysvoid_previous_filter,}$VK_LOADER_DRIVERS_DISABLE ;;
    esac
    unset sysvoid_previous_filter
    export VK_LOADER_DRIVERS_DISABLE
fi
