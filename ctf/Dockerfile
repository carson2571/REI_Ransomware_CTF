# REI - "rei1" file server (training lab)
# A deliberately simple SSH box for practicing data-at-rest encryption.
FROM debian:bookworm-slim

ARG CISO_PASSWORD=iLoVecAmPing88!

RUN apt-get -o Acquire::http::Pipeline-Depth=0 -o Acquire::Retries=3 update \
 && DEBIAN_FRONTEND=noninteractive apt-get -o Acquire::http::Pipeline-Depth=0 -o Acquire::Retries=3 install -y --no-install-recommends \
      openssh-server gnupg sudo python3 file tree less nano vim-tiny coreutils tar gzip ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# --- Users -----------------------------------------------------------------
# ciso : the player. No general sudo - only the grader.
RUN useradd -m -s /bin/bash ciso \
 && echo "ciso:${CISO_PASSWORD}" | chpasswd \
 && groupadd finance \
 && usermod -aG finance ciso

# --- SSH hardening (for a lab box) -----------------------------------------
RUN mkdir -p /run/sshd \
 && sed -ri 's/^#?PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config \
 && sed -ri 's/^#?PasswordAuthentication.*/PasswordAuthentication yes/' /etc/ssh/sshd_config \
 && echo "AllowUsers ciso" >> /etc/ssh/sshd_config \
 && echo "PrintMotd yes" >> /etc/ssh/sshd_config \
 && rm -f /etc/update-motd.d/* /etc/legal

# --- Lab content -----------------------------------------------------------
COPY scripts/seed.py      /opt/lab/seed.py
COPY scripts/grader.py    /opt/lab/grader.py
COPY scripts/check-mission /usr/local/bin/check-mission
COPY scripts/motd         /etc/motd
COPY inbox/               /opt/lab/inbox/

RUN python3 /opt/lab/seed.py \
 && chmod 700 /opt/lab \
 && chmod 700 /opt/lab/grader.py \
 && chmod 755 /usr/local/bin/check-mission \
 && echo "ciso ALL=(root) NOPASSWD: /usr/bin/python3 /opt/lab/grader.py" > /etc/sudoers.d/grader \
 && chmod 440 /etc/sudoers.d/grader

EXPOSE 22
CMD ["/usr/sbin/sshd", "-D", "-e"]
