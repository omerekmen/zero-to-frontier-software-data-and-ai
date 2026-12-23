#!/usr/bin/env bash
# Starts the SSH server of the practice machine.
ssh-keygen -A > /dev/null       # every machine makes host keys of its own
echo 'ada:let me in' | chpasswd # for the first visit only
mkdir --parents /run/sshd
exec /usr/sbin/sshd -D -e
