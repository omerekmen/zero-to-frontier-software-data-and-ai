# A Linux machine for experiments: whatever happens in it, your own computer stays as it is.
FROM ubuntu:26.04

RUN apt-get update && apt-get install --yes --no-install-recommends apt-utils curl file gpg gpg-agent \
    jq less nano openssh-client openssh-server python3 rsync shellcheck sudo tmux tree \
    && rm -rf /var/lib/apt/lists/* /etc/ssh/ssh_host_* \
    && echo 'debconf debconf/frontend select Noninteractive' | debconf-set-selections

# Ada takes care of the server and may use sudo. Ben has just joined.
RUN groupadd rides \
    && useradd --create-home --shell /bin/bash --groups sudo,rides ada \
    && useradd --create-home --shell /bin/bash ben \
    && echo '%sudo ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/no-password

COPY . /course
RUN install --directory --owner ada --group rides /srv/rides \
    && python3 /course/make_log.py > /srv/rides/rides.log \
    && printf 'Lisbon,325,95\nMadrid,350,110\nPorto,300,90\n' > /srv/rides/prices.csv \
    && echo 'PAYMENT_KEY=only-an-example' > /srv/rides/keys.env \
    && chown ada:rides /srv/rides/* && chmod 640 /srv/rides/keys.env \
    && touch --date '2026-12-23 21:05' /srv/rides/*

USER ada
WORKDIR /home/ada
CMD ["bash"]
