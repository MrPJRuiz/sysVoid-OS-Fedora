#!/bin/sh
# Also covers sessions started independently of the login manager.
if [ -r /run/sysvoid-nouveau.env ]; then
    . /run/sysvoid-nouveau.env
    export VK_LOADER_DRIVERS_DISABLE
fi
