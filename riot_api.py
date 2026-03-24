import requests
import urllib3

from config import api_key

# Just for console logging declutter. Since the SSL is bunk, you'll get the same urllib3
# warning on every remote API call. This just makes console readout easier to follow.

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

"""

    riot_api.py
    
        This is a super basic Riot API library specifically for League of Legends data,
        I'm using requests to make simply GET requests to API endpoints, and returning data
        to be used. Ideally, I don't proces any data in this file. It is simply being passed on
        to some other function.
        
        There are simple functions here for both the remote APIs and the Live Client API.
        
        All remote API requests use getDataFromRequest(), while all local API requests
        use getDataFromLocalRequest(). I am 

"""

# This is default header for all API calls. All headers must at minimum contain API key.

defaultApiHeader = {

    "X-Riot-Token": api_key
}

# Base url path. All API calls are just addons to this. Using americas as default because that is my location.

urlBase = "https://americas.api.riotgames.com"

"""

    getDataFromRequest():
        Generic GET request function that all other library functions call from. This is to avoid redundant code, since each GET request follows
        basically the same idea.

    ARGS:
        string requestUrl: API endpoint url. This will consist of baseUrl + Endpoint + Variables.

    RETURN:
        On success, returns the JSON response to given request.
        On failure, prints error message and returns None.

"""

def getDataFromRequest(requestUrl):
    
    #print(requestUrl)
    
    response = requests.get(requestUrl, headers=defaultApiHeader, verify=True)
    
    if(response.status_code == 200):
        
        data = response.json()
        
        return data
        
    else:
        
        print(createErrorMessage(response.status_code))
        
        return None

"""

    getDataFromLocalRequest():
        Generic GET request function for local Live Client API data. This data is stored locally on client machine, and can be accessed through an API endpoint.

    ARGS:
        string requestUrl: Local endpoint url.

    RETURN:
        On success, returns the JSON response to given request.
        On failure, prints error message and returns None.

"""

def getDataFromLocalRequest(requestUrl):
    
    try:
    
        response = requests.get(requestUrl, verify=False)

        data = response.json()
        
        return data
            
    except requests.exceptions.RequestException:
        
        return None

"""

    getLocalEventData():
        Function to grab list of events in local game. Needed to check if game has started on client side.
        
    ARGS:
        None.
        
    RETURN:
        On success, this function returns a list of events for current running local game.
        On failure, this function returns None.

"""

def getLocalEventData():
    
    url = "https://127.0.0.1:2999/liveclientdata/eventdata"
    
    data = getDataFromLocalRequest(url)
    
    if data is not None:
        
        return data
    
    else:
        
        print("Local event data could not be grabbed.")
        
        return None

"""

    getPlayerListData():
        Function to grab list of all active players information. Needed for individual stat checking for players.
        
    ARGS:
        None.
        
    RETURN:
        On success, this function returns a list of players for current running local game.
        On failure, this function returns None.

"""

def getPlayerListData():
    
    url = "https://127.0.0.1:2999/liveclientdata/playerlist"
    
    data = getDataFromLocalRequest(url)
    
    if data is not None:
        
        return data
    
    else:
        
        print("All player data could not be grabbed.")
        
        return None
        
"""

    getActivePlayerData():
        Function to grab list of all active players information. Needed for individual stat checking for players.
        
    ARGS:
        None.
        
    RETURN:
        On success, this function returns a list of players for current running local game.
        On failure, this function returns None.

"""

def getActivePlayerData():
    
    url = "https://127.0.0.1:2999/liveclientdata/activeplayer"
    
    data = getDataFromLocalRequest(url)
    
    if data is not None:
        
        return data
    
    else:
        
        print("Local player data could not be grabbed.")
        
        return None

"""

    getActivePlayerName():
        Function to grab the name of the local machine active player.
        
    ARGS:
        None.
        
    RETURN:
        On success, this function returns a the combined (name + tagline) of active player.
        On failure, this function returns None.

"""

def getActivePlayerName():
    
    url = "https://127.0.0.1:2999/liveclientdata/activeplayername"
    
    data = getDataFromLocalRequest(url)
    
    if data is not None:
        
        return data
    
    else:
        
        print("Local player name could not be grabbed.")
        
        return None

"""

    getPuuidFromName(): 
        Function to grab encrypted PPUID from a given Riot account to perform API calls on.
        PPUID is needed to perform other API calls to get player data. Since I am using this as
        a personal project, I default all accounts to my specific area.
        
    ARGS:
        string accountName: Name of account, should be passed as a string.
        string tagLine: Region identifier, should be passed as a string WITHOUT leading '#' (i.e., 'NA1', not '#NA1').
        
    RETURN:
        On success, returns the encrypted PPUID of given account, as a 78-character long string.
        On failure, returns None.

"""

def getPuuidFromName(accountName, tagLine):
    
    url = f"{urlBase}/riot/account/v1/accounts/by-riot-id/{accountName}/{tagLine}"
    
    data = getDataFromRequest(url)
    
    if(data is not None):
        
        return data["puuid"]
        
    else:
        
        print("Could not retrieve PUUID.")

        return None
        
"""

    getMatchesFromPuuid(): 
        Function to grab list of match IDS from a given PUUID. This list can then be used in further API 
        calls to get more detailed data.
        
    ARGS:
        string puuid: PUUID of account. Should be passed as a string.
        int numMatches: Number of matches to return, starting from most recent.
        
    OPTIONAL ARGS:
        long startTime: Beginning epoch timestamp (June 16th, 2021).
        long endTime:   End epoch timestamp.
        int queue:      Queue ID.
        string type:    Match type.
        int start:      Starting index. Deafults to 0.
        int count:      Number of match IDS to return. Defaults to 20. Valid range [0-100].
        
    RETURN:
        On success, returns a list of match IDS corresponding to query parameters.
        On failure, returns None.

""" 
    
def getMatchesFromPuuid(puuid, numMatches):
    
    if numMatches < 0 or numMatches > 100:
        
        print("Invalid numMatches value. Must be between 0-100.")
        
        return None
    
    url = f"{urlBase}/lol/match/v5/matches/by-puuid/{puuid}/ids?count={numMatches}"
    
    data = getDataFromRequest(url)
    
    if(data is not None):

        return data
        
    else:
        
        print("Could not retrieve Match ID list.")

        return None
   
"""

    getMatchTimelineFromId():
        Function to grab individual match timeline data from a given match ID. Match IDS can be grabbed from 
        list returned by getMatchesFromPuuid(). Match data is distinct from match timeline data.
        Match timeline data seems to consist of "frames", which are snapshots of game/player data taken once a minute.
        Can use this data for some simple charting. Can be narrowed down to individual players.
        
    ARGS:
        int matchId: Individual match ID.
        
    RETURN:
        On success, returns 

"""

def getMatchTimelineDataFromId(matchId):
    
    url = f"{urlBase}/lol/match/v5/matches/{matchId}/timeline"
    
    data = getDataFromRequest(url)
    
    if data is not None:
        
        return data
    
    else:
        
        print(f"Match data could not be pulled for ID {matchId}")
        
        return None
   
"""

    GetMatchFromId(matchId):
        Function to return match data for given matchId. Contains extensive data for each player in the game, basically everything that would be found
            in after game screen and more. Way more. This is endpoint to use to get detailed stats about player.
            
        ARGS:
            int matchId: Individual match ID.
            
        RETURN:
            On success, returns the match data corresponding to match ID.
            On failure, print error message, and return None.

"""   
   
def getMatchDataFromId(matchId):
    
    url = f"{urlBase}/lol/match/v5/matches/{matchId}"
    
    data = getDataFromRequest(url)
    
    if data is not None:
        
        return data
        
    else:
        
        print(f"Data could not be pulled for ID {matchId}")
        
        return None
   
   
"""

    GetLiveMatchData():
        Function to grab live match data from client machine. Calls getDataFromLocalRequest().
            
        ARGS:
            None.
            
        RETURN:
            On success, returns live match data at point in time.
            On failure, print error message, and return None.

""" 
   
def getLiveMatchData():
    
    url = "https://127.0.0.1:2999/liveclientdata/allgamedata"
    
    data = getDataFromLocalRequest(url)
    
    if data is not None:
        
        return data
        
    else:
        
        print(f"Data could not be pulled for current match.")
        
        return None
    
    
   
"""

    createErrorMessage():
        Function to create customed error message for failed API calls. This is needed because
        non-200 reponse codes are not guaranteed to have a JSON body or a body at all. They advise that
        
        'Logic within your application should fail gracefully based the response code alone, and should not rely on the response body.'

    ARGS:
        int status_code: Status code of reponse. Needed to determine which error occurred. I based messages
        off of what the Riot API developer docs detailed.
        
    RETURN:
        Will always return a string containing the original status code and corresponding error message.
        

"""
    
def createErrorMessage(status_code):
    
    errorMsg = "Unexpected error occurred." 

    match status_code:
        case 400:
            errorMsg = "Sytax error in request."
        case 401:
            errorMsg = "Unauthorized credentials for request. Check API key access."
        case 403:
            errorMsg = "Forbidden. Possible invalid request path or invalid API key."
        case 404:
            errorMsg = "No match for given request."
        case 405:
            errorMsg = "Given method not allowed."
        case 415:
            errorMsg = "Unsupported request body format."
        case 429:
            errorMsg = "API rate limit exceeded."
        case 500:
            errorMsg = "Unexpected internal server error."
        case 502:
            errorMsg = "Bad gateway."
        case 503:
            errorMsg = "Server currently unavailable to handle requests."
        case 504:
            errorMsg = "Gateway timeout."
            
    return f"{status_code}: {errorMsg}"
        
"""

    getLatestVersion():
        Function to grab latest version of game for use when converting Item IDs to names.
        
        https://ddragon.leagueoflegends.com/api/versions.json -> Contains all versions of game.

    ARGS:
        None.
        
    RETURN:
        On success, returns all versions of game.

"""        
        
def getVersionData():
    
    url = "https://ddragon.leagueoflegends.com/api/versions.json"
    
    response = requests.get(url)
    
    if response.status_code == 200:
        
        data = response.json()
        
        return data
    
    else:
        
        print("Version data could not be pulled.")
        
        return None

"""

    getItemData():
        Function to grab item data.
        
        https://ddragon.leagueoflegends.com/cdn/{gameVersion}/data/en_US/item.json -> Contains all item data for specific version.

    ARGS:
        string gameVersion: Version of game to grab item data from.
        
    RETURN:
        On success, returns data for all items in version of game specified.

"""     
        
        
def getItemData(gameVersion):
    
    url = f"https://ddragon.leagueoflegends.com/cdn/{gameVersion}/data/en_US/item.json"
    
    response = requests.get(url)
    
    if response.status_code == 200:
        
        data = response.json()
        
        return data
    
    else:
        
        print("Item data could not be pulled.")
        
        return None
        