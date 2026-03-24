import csv
import json
import time
import os

from openpyxl import Workbook
from openpyxl import load_workbook
from openpyxl.styles import Alignment, PatternFill
from openpyxl.utils import get_column_letter

from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np

import riot_api

from config import account_name, account_tagline, account_puuid

"""

    riot_api_processing.py
        
        This is a program for collecting and doing stuff with League of Legends game data for
        an individual player. Basic program layout is:
        
        START
        |
        waitForGameConnection()
        |
        waitForGameStart()
        |
        playerStatPollingLoop()
        |
        TBD: collect after game stats not available in Local API.
        |
        Generate graphics for collected data.
        |
        END
        
        Uses riot_api.py for all calls and data gathering.
        
        TODO:
        
            O - After game stats collecting.
            O - Write after game data to spreadsheet.
            O - Rename live game data files to correct matchId

"""

numEvents = 0
outputFilePath = "output.csv"
file = open(outputFilePath, "w", newline='')
playerInfo = []

spreadsheet = "matchStats.xlsx"
    
"""

    waitForGameConnection():
        This function attempts to access the Local Client Data in a loop until it is successful.
        There's probably a better way to check when a game has started, but for right now, this does a
        decent job. The response from activeplayername endpoint is a single string, so it's not too intensive.

    ARGS:
        None.
        
    Return:
        This function should not return, it runs indefinitely until pregame has loaded,
        at which point it calls waitForGameStart().

"""    
    
def waitForGameConnection():
    
    hasGameLoaded = False
    
    while not hasGameLoaded:
        
        data = riot_api.getActivePlayerName()
        
        if data is not None:
            
            print("Game loaded.")
            
            hasGameLoaded = True
            
    waitForGameStart()
    
"""

    waitForGameStart():
        This is similar to waitForGameConnection(), except that this is checking actual start, i.e. when the local player
        actually loads into the game. It does this by chcking that the Events list has at least 1 event.
        The first event will always be  something like:
        
            {
                "EventID": 0,
                "EventName": "GameStart",
                "EventTime": 0.021809399127960205
            },
            
    ARGS:
        None
        
    RETURN:
        This function should not return. Similar to waitForGameConnection(), it runs indefinitely until the game has loaded,
        at which point it calls playerStatPollingLoop().

"""

def waitForGameStart():
    
    hasGameStarted = False
    
    while not hasGameStarted:
        
        data = riot_api.getLocalEventData()
        
        if data is not None:
            
            try:
            
                if len(data["Events"]):
                    
                    print("Game started.")
                    
                    playerName = riot_api.getActivePlayerName()
                    
                    hasGameStarted = True
                    
            except KeyError:
                
                continue
                
    playerStatPollingLoop(playerName, 1)
 
"""

    playerStatPollingLoop():
        Main loop for collecting player data. Performs some work on data
        and API calls in a set loop at a given interval.
        
    ARGS:
        string playerName: Name of local machine player to grab stats for.
        float pollingInterval: Interval in seconds at which processing functions will be called.
            Functions called every (1 / pollingInterval) seconds.
            This should not be made too low. There is slight overhead for all of these API functions (~0.07s).
            I am using a 1 second interval since the data I am collecting does not occur extremely often.

    RETURN:
        This function does not return. It will run indefinitely unless stopped manually
        or by error.

"""    
    
def playerStatPollingLoop(playerName, pollingInterval):
    
    print(f"Starting polling for player {playerName}")
    
    print(f"Starting statistics collection for {playerName}")
    
    global file, outputFilePath
    
    while not isGameOver():
        
        start = time.time()
        
        writeActivePlayerScores(playerName)
        
        time.sleep(max(0, pollingInterval - (time.time() - start)))

    print("Game ended. Collection finished.")
    
    file.close()
    
    # When above loop exits, we can begin to process collected data.
    # TO DO: Make some functions for collecting and compiling after game stats.
    # 
    
    generatePlayerStatChart(outputFilePath)
    
    name = playerName[:-4]
    tagline = playerName[-3:]
    
    puuid = riot_api.getPuuidFromName(name, tagline)
    
    if puuid is not None:
            
        mostRecentGameId = riot_api.getMatchesFromPuuid(puuid)[0]

        writeMatchDataToSpreadsheet(getPostGameStats(playerName, mostRecentGameId))
    
    # Now that live and post game data have been handled, we can start cycle again for next game.
    # This means we don't have to restart program for each game.
    
    waitForGameConnection()

"""

    writeActivePlayerScores()
        Function to write active player scores (kills, assists, deaths, creep, ward) to a CSV file.
        
    ARGS:
        string playerName: Riot ID name of active player.
        
    RETURN:
        This function should not return. It only writes to CSV.

"""

def writeActivePlayerScores(playerName):
    
    global file
    
    data = riot_api.getPlayerListData()
        
    if data is not None:
        
        for player in data:
            
            if(player["riotId"] == playerName):
                
                playerScores = player["scores"]
                
                writer = csv.writer(file)
                writer.writerows([playerScores.values()])
                
                break

"""

    isGameOver():
        Basic function to check if the has been won or lost. It does this by checking if the latest event to occur was something like:
        
            {'EventID': 9, 'EventName': 'GameEnd', 'EventTime': 91.29872131347656, 'Result': 'Win'}
            
        If it matches, we can move from our main data collection function to our processing ones.

    ARGS:
        None.
        
    RETURN:
        This function should return True when the event has EventName 'GameEnd', and
        False otherwise. 
        
        IMPORTANT: I have not tested this on disconnects.

"""

def isGameOver():
    
    data = riot_api.getLocalEventData()
    
    if data is not None:
        
        try:
        
            data = data["Events"][-1]
        
            return data["EventName"] == "GameEnd"

        except TypeError:
            
            print("Connection lost.")
            
            return False

"""

    generatePlayerStatChart(file):
        Function to generate combined stat chart using data stored in CSV file created in
        playerStatPollingLoop(). Saves PNG of chart in same directory as program.

    ARGS:
        string statFilePath: Path to CSV file used to generate chart. 
        
    RETURN:
        This function does not return. On sucess, A PNG of the chart will ge be saved
        in program directory.

"""

def generatePlayerStatChart(statFilePath):
    
    labels = ["Assists", "Creep", "Deaths", "Kills", "Wards"]
    
    data = np.loadtxt(statFilePath, delimiter=",")
    
    time = np.arange(len(data)) / 60.0
    
    for i in range(data.shape[1]):
        plt.plot(time, data[:,i], label=labels[i])
        
    max_minute = int(time[-1])
    plt.xticks(np.arange(0, max_minute + 1, 1))
    plt.xlabel("Time (minutes)")
    plt.title("Player Stats Over Game Duration")
    plt.legend()
    
    plt.savefig("stats.png")
    
    plt.show()

"""

    getPostGameStats()
        Function to collect post game stats for active player. This uses the Remote Riot League API
        to grab the data for a match, given its ID.

    ARGS:
        string matchId: Match ID of match to grab data from.

"""

def getPostGameStats(playerName, matchId):
    
    print(f"Grabbing stats for {matchId}")
    
    GameData = riot_api.getMatchDataFromId(matchId)
    
    gameInfo = GameData["info"]
    
    startTimeStamp = gameInfo["gameStartTimestamp"] / 1000
    endTimeStamp = gameInfo["gameEndTimestamp"] / 1000
    
    timeInfo = getDateInfoFromTimestamps(startTimeStamp, endTimeStamp)
    
    itemIdList = []
    
    for player in gameInfo["participants"]:
        
        # All player data collection happens inside of here.
        
        if player["riotIdGameName"] == playerName:
            
            if player["individualPosition"] != "UTILITY":
                
                print(f"Skipping {matchId}")
                
                return None
                
                break
            
            for i in range(0,7):
                
                try:
                    
                    itemIdList.append(player[f"item{i}"])
                    
                except KeyError:
                    
                    continue
            
            itemNameList = itemIdsToNames(itemIdList)
            
            # Could not think of a better way to do this. Just wanted to avoid making 20 different variables.
            # Especially since I need to pass this to other functions to write to spreadsheet.
            
            matchData = {
    
                "date":                             timeInfo["date"],
                "duration":                         f"{(f"{timeInfo["hours"]}:") if timeInfo["hours"] > 0 else ""}{timeInfo["minutes"]}:{timeInfo["seconds"]}",
                "win":                              player["win"],
                "champion":                         player["championName"],
                "role":                             player["role"],
                "goldPerMinute":                    player["challenges"]["goldPerMinute"],
                "kda":                              player["challenges"]["kda"],
                "kills":                            player["kills"],
                "deaths":                           player["deaths"],
                "assists":                          player["assists"],
                "killParticipation":                player["challenges"]["killParticipation"],
                "saveAllyFromDeath":                player["challenges"]["saveAllyFromDeath"],
                "wardTakedowns":                    player["challenges"]["wardTakedowns"],
                "wardsGuarded":                     player["challenges"]["wardsGuarded"],
                "goldEarned":                       player["goldEarned"],
                "goldSpent":                        player["goldSpent"],
                "items":                            ", ".join(itemNameList),
                "wardsPlaced":                      player["wardsPlaced"],
                "wardsKilled":                      player["wardsKilled"],
                "visionScore":                      player["visionScore"],
                "totalDamageShieldedOnTeammates":   player["totalDamageShieldedOnTeammates"],
                "totalHealsOnTeammates":            player["totalHealsOnTeammates"],
                "totalUnitsHealed":                 player["totalUnitsHealed"],
                "queueId":                          gameInfo["queueId"]
                            
            }
            
            return(matchData)
            
"""

    getDateInfoFromTimestamps():
        Helper function to get game date and duration from match data. Used in getPostGameStats().
        
    ARGS:
        int startTimeStamp: UNIX timestamp of start of game.
        int endTimeSTamp: UNIX timestamp of end of game.
        
    RETURN:
        On success, this function returns a dictionary storing the game date,
        and the hours, minutes, and seconds corresponding to the difference between the two timestamps.

""" 

def getDateInfoFromTimestamps(startTimeStamp, endTimeStamp):
    
    gameDate = datetime.fromtimestamp(startTimeStamp).strftime('%m/%d/%Y')
            
    startTime = datetime.fromtimestamp(startTimeStamp)
    endTime = datetime.fromtimestamp(endTimeStamp)
    
    duration = endTime - startTime
    
    total_seconds = int(duration.total_seconds())

    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
            
    return {"date": gameDate, "hours": hours, "minutes": minutes, "seconds": seconds}

"""

    itemIdsToNames():
        Function to generate a list of Item names from a given list of Item IDs.
        
    ARGS:
        list[int] itemIds: List of integers corresponding to item IDs.
        
    RETURN:
        On success, returns a list of strings, each string being the name of the corresponding passed item ID.
        If gameData or latestGameVersion cannot be found, the function returns an empty list instead.

"""

def itemIdsToNames(itemIds):
    
    itemNames = []
    
    gameData = riot_api.getVersionData()
    
    if gameData is not None:
        
        latestGameVersion = gameData[0]
    
        itemData = riot_api.getItemData(latestGameVersion)
        
        if itemData is not None:
        
            for id in itemIds:
                
                if id: 
                    
                    itemNames.append(itemData["data"][str(id)]["name"])
                
                else:
                    
                    itemNames.append("None")
                
    return itemNames

"""

    writeMatchDataToSpreadsheet():
        Function to write data collected in getPostGameStats to a spreadsheet.
        
    ARGS:
        dict matchData: Dictionary containing API (key, value) pairs.
        
    RETURN:
        This function does not return. On sucess, it will have either appending to an exisiting spreadhseet,
        or created and written to a new one if one does not currently exist.

"""

def writeMatchDataToSpreadsheet(matchData):
    
    keys = list(matchData.keys())
    values = list(matchData.values())
    
    if os.path.exists(spreadsheet):
        
        workbook = load_workbook(filename = spreadsheet)
        
        worksheet = workbook.active
      
    else:
        
        workbook = Workbook()
        
        worksheet = workbook.active
        
        worksheet.append(keys)
        
        for column, key, in enumerate(keys[:-1], start=1):
            
            worksheet.column_dimensions[get_column_letter(column)].width = max(len(key), 16)
        
    row = worksheet.max_row + 1
    
    for column, value in enumerate(values[:-1], start=1):
        cell = worksheet.cell(row=row, column=column, value=value)
        cell.alignment = Alignment(horizontal="left")
        
        if column == 1 and matchData["queueId"] == 420:
            
            print("RANKED")
            
            cell.fill = PatternFill(start_color="c892ff", end_color="c892ff", fill_type="solid")
        
        if isinstance(value, float):
            
            cell.number_format = "0.00"
        
        if isinstance(value, bool):
        
            if value == True:
                
                cell.fill = PatternFill(start_color="00a933", end_color="00a933", fill_type="solid")
                cell.value = "WON"
                
            if value == False:
                
                cell.fill = PatternFill(start_color="f10d0c", end_color="f10d0c", fill_type="solid")
                cell.value = "LOST"
                
    workbook.save(spreadsheet)
 
"""

    writeLastNMatchesToSpreadsheet():
        Function to grab match data for last N matches, and write it to spreadsheet.
        
    ARGS:
        int numMatches: Number of matches to pull. Must be between 0-100 inclusive.
        
    RETURN:
        This function does not return. On sucess, a new row will be added to match stat spreadsheet.

""" 
 
def writeLastNMatchesToSpreadsheet(numMatches):

    playerName = "NotCmajic53#NA1"
    
    name = playerName[:-4]
    tagline = playerName[-3:]
    
    puuid = riot_api.getPuuidFromName(name, tagline)
    
    if puuid is not None:
            
        matchIdList = riot_api.getMatchesFromPuuid(puuid, numMatches)
        
        for matchId in reversed(matchIdList):
            
            data = getPostGameStats(name, matchId)
            
            if data is not None:
                
                writeMatchDataToSpreadsheet(data)

"""

    Main loop could really be anything. waitForGameConnection() here means that program should
    only have to be run once per playtime. It should theoretically run until killed by user.

"""
  
if __name__ == '__main__':
    
    # All processing stuff should go here.
    
    waitForGameConnection()