# deploy/firewall/block_outside_access.sh

Written on 31 October 2026. The user's router puts this machine in its DMZ, so every port reaches it from the internet. An outside test (check-host.net, Indian node) connected to UBI's and tradingmachine's Redis, MongoDB and TimescaleDB on 1002–1004 and 2002–2004, and to SSH on 22. All of them asked for a password, but the user asked for everything except the website to be blocked from outside the home network. They chose to keep the DMZ and do it with ufw rather than switch the router to forwarding 80 and 443 only.

- ufw alone cannot do it, because Docker's rules for published ports sit ahead of ufw's. Docker leaves the `DOCKER-USER` chain for the administrator, so the script declares it in `/etc/ufw/after.rules`, where `ufw reload` and every boot restore it. This is the approach of the ufw-docker project. Docker 29.8 on this machine uses the iptables driver through iptables-nft, the same backend as ufw.
- The website is matched by its original destination (`--ctorigdst 192.168.1.2 --ctorigdstport 80/443`), because by the time a packet reaches DOCKER-USER, Docker has already rewritten its destination to the container's address.
- Only traffic arriving on `eno1` is filtered, so containers talking to each other, and Tailscale devices reaching published ports, are untouched.
- `ufw allow from 192.168.1.0/24` and `allow in on tailscale0` keep everything working from home and from the phone. UDP 41641 stays open so Tailscale can make direct connections instead of relaying.
- Rules open to the whole internet are deleted with ufw's own y/n prompt, highest number first so the remaining numbers stay valid. The selection was tested on sample `ufw status numbered` output.
- The script saves `/etc/ufw/*.rules` to `/etc/ufw/backup-<time>/` first. To undo it, copy those files back and run `sudo ufw reload`.
